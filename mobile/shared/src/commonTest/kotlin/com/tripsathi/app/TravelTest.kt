package com.tripsathi.app

import io.ktor.client.*
import io.ktor.client.engine.mock.*
import io.ktor.http.*
import kotlinx.coroutines.test.runTest
import kotlinx.serialization.json.*
import kotlin.test.*

private class MemoryVault : Vault {
    var cookie: String? = null
    var cleared = false
    override var appearance = "System"
    override fun readSession() = cookie
    override fun writeSession(token: String?) { cookie = token }
    override fun encrypt(snapshot: ByteArray) = snapshot
    override fun decrypt(data: ByteArray) = data
    override fun clearDownloads() { cleared = true }
}

private class MemoryStore : Store {
    val cache = mutableMapOf<String, Cached>()
    val rows = mutableMapOf<String, Download>()
    override suspend fun cached(key: String) = cache[key]
    override suspend fun put(row: Cached) { cache[row.name] = row }
    override suspend fun put(row: Download) { rows[row.version] = row }
    override suspend fun downloads() = rows.values.toList()
    override suspend fun forget(version: String) { rows.remove(version) }
    override suspend fun expire(now: Long) { rows.keys.removeAll(rows.filterValues { it.expires <= now }.keys) }
    override suspend fun clearDownloads() { rows.clear() }
}

private val input = Trip(days = 3, party_size = 4, budget_npr = 60000, interests = listOf("nature","wildlife"), preferences = "private note")
private val estimate = Estimate("within", 47336, 58936, remaining = 1064)
private val snapshot = Itinerary("Chitwan", "D02", 3, 4, 60000, input.interests, "a".repeat(64), Plan(emptyList(), estimate, emptyList()), saved_at = "2026-12-31")
private fun api(vault: Vault, handler: MockRequestHandler) = TripApi("https://test.example", vault, HttpClient(MockEngine(handler)))

class TravelTest {
    @Test fun pricesAndMissingQuotes() {
        assertEquals("NPR 47,336–58,936", amount(estimate.low, estimate.high))
        assertEquals("Quote needed", amount(5, null))
        assertEquals("Within budget", estimate.label)
        assertEquals("NPR 1,064 left at the upper estimate", estimate.copy(shortfall = 0).note)
        assertTrue("NPR 78,000 over budget" in estimate.copy(simulated = true, shortfall = 78000).note)
        assertEquals("Simulated estimate", estimate.copy(simulated = true).label)
        assertEquals("Incomplete estimate", estimate.copy(status = "incomplete").label)
        assertEquals("Timing unavailable", estimate.copy(status = "unavailable").label)
    }

    @Test fun destinationChangesAndDuration() {
        val old = input.request("D02").copy(early_buses = true, stops = listOf(Edit("N05", "fit")))
        assertEquals(old, input.request("D02", old))
        assertTrue(input.copy(days = 4).request("D02", old).stops.isEmpty())
        assertFalse(input.request("D03", old).early_buses)
        assertFalse("preferences" in json.encodeToString(input.request("D02")))
        assertFalse("destination_id" in json.encodeToString(input))
    }

    @Test fun expiredSessionRetainsOfflineCopiesUntilDayThirty() = runTest {
        val db = MemoryStore()
        val vault = MemoryVault()
        val repo = Repository(api(vault) { error("No network during offline reads") }, db, vault)
        val start = nowMillis()
        repo.download("one", snapshot)
        assertTrue(db.rows.values.first().expires in (start + RETENTION)..(nowMillis() + RETENTION))
        db.expire(start + 11 * DAY)
        assertEquals(snapshot, repo.unlock(null).single().itinerary)
        db.expire(start + 31 * DAY)
        assertTrue(repo.unlock(null).isEmpty())
    }

    @Test fun switchAccountAndRemoveDeletedTrip() = runTest {
        val db = MemoryStore()
        val vault = MemoryVault()
        val repo = Repository(api(vault) { error("Unexpected request") }, db, vault)
        repo.download("one", snapshot)
        repo.reconcile("one", emptySet())
        assertTrue(db.rows.isEmpty())
        repo.download("one", snapshot)
        assertTrue(repo.unlock("two").isEmpty())
        assertTrue(vault.cleared)
    }

    @Test fun publicRequestsNeverSendCookies() = runTest {
        val vault = MemoryVault()
        val api = api(vault) { req ->
            when (req.url.encodedPath) {
                "/api/auth/login" -> {
                    assertEquals("1", req.headers["X-TripSathi"])
                    respond("{}", headers = headersOf(HttpHeaders.SetCookie, "tripsathi_session=example; Secure; HttpOnly; Path=/api/auth"))
                }
                "/api/auth/session" -> {
                    assertTrue("tripsathi_session=example" in req.headers[HttpHeaders.Cookie].orEmpty())
                    respond("""{"user":null,"role":"guest","account_id":null}""")
                }
                else -> { assertNull(req.headers[HttpHeaders.Cookie]); respond("[]") }
            }
        }
        api.call("auth/login", buildJsonObject {})
        assertEquals("example", vault.readSession())
        api.session()
        api.call("destinations")
        api.forgetSession()
        assertNull(vault.readSession())
    }

    @Test fun staleSaveSurfacesServerConflict() = runTest {
        val api = api(MemoryVault()) { req ->
            assertEquals("/api/auth/trips/" + snapshot.version, req.url.encodedPath)
            assertEquals(HttpMethod.Post, req.method)
            assertFalse("preferences" in req.body.toByteArray().decodeToString())
            respond("""{"detail":"Rebuild the plan"}""", HttpStatusCode.Conflict)
        }
        val failure = assertFailsWith<Problem> { api.save(snapshot) }
        assertEquals(409, failure.code)
        assertEquals("Rebuild the plan", failure.message)
    }
}
