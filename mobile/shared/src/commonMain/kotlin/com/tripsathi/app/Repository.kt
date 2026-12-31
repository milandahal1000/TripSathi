package com.tripsathi.app

import androidx.room.*
import androidx.sqlite.driver.bundled.BundledSQLiteDriver
import io.ktor.client.*
import io.ktor.client.plugins.*
import io.ktor.client.request.*
import io.ktor.client.statement.*
import io.ktor.http.*
import kotlinx.coroutines.CancellationException
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.*
import kotlin.time.Clock

fun nowMillis() = Clock.System.now().toEpochMilliseconds()
const val DAY = 86_400_000L
const val RETENTION = 30 * DAY
const val PRODUCTION = "https://tripsathi-production.up.railway.app"

interface Vault {
    fun readSession(): String?
    fun writeSession(token: String?)
    fun encrypt(snapshot: ByteArray): ByteArray
    fun decrypt(data: ByteArray): ByteArray
    fun clearDownloads()
    var appearance: String
}

interface Device {
    suspend fun google(challenge: Challenge): String?
    suspend fun confirmUnlock(): Boolean
    suspend fun clearGoogle()
    fun openUrl(url: String)
    fun contact(topic: String, message: String)
    fun copy(text: String)
    fun export(trip: Itinerary, share: Boolean)
}

@Entity data class Cached(@PrimaryKey val name: String, val value: String, val updated: Long)
@Entity data class Download(@PrimaryKey val version: String, val owner: String, val expires: Long, val bytes: ByteArray)

@Dao interface Store {
    @Query("SELECT * FROM Cached WHERE name=:key") suspend fun cached(key: String): Cached?
    @Insert(onConflict = OnConflictStrategy.REPLACE) suspend fun put(row: Cached)
    @Insert(onConflict = OnConflictStrategy.REPLACE) suspend fun put(row: Download)
    @Query("SELECT * FROM Download ORDER BY expires DESC") suspend fun downloads(): List<Download>
    @Query("DELETE FROM Download WHERE version=:version") suspend fun forget(version: String)
    @Query("DELETE FROM Download WHERE expires<=:now") suspend fun expire(now: Long)
    @Query("DELETE FROM Download") suspend fun clearDownloads()
}

@Database(entities = [Cached::class, Download::class], version = 1, exportSchema = false)
@ConstructedBy(TripDatabaseConstructor::class)
abstract class TripDatabase : RoomDatabase() {
    abstract fun store(): Store
}

@Suppress("NO_ACTUAL_FOR_EXPECT")
expect object TripDatabaseConstructor : RoomDatabaseConstructor<TripDatabase> {
    override fun initialize(): TripDatabase
}

fun database(builder: RoomDatabase.Builder<TripDatabase>) = builder.setDriver(BundledSQLiteDriver()).build()

class Problem(val code: Int, override val message: String) : Exception(message)

// A single first-party API origin. Never share this client's cookies with photos or external links.
class TripApi(val origin: String, private val vault: Vault, private val client: HttpClient = HttpClient {
    followRedirects = false
    install(HttpTimeout) {
        requestTimeoutMillis = 95_000
        socketTimeoutMillis = 95_000
        connectTimeoutMillis = 20_000
    }
}) {
    private var challenge: String? = null
    fun forgetSession() {
        challenge = null
        vault.writeSession(null)
    }

    suspend fun call(path: String, body: JsonObject? = null, delete: Boolean = false): String {
        require(path.matches(Regex("[A-Za-z0-9/]+")))
        val auth = path.startsWith("auth/")
        val response = try {
            client.request("$origin/api/$path") {
                method = when {
                    delete -> HttpMethod.Delete
                    body != null -> HttpMethod.Post
                    else -> HttpMethod.Get
                }
                if (auth) {
                    if (method != HttpMethod.Get) header("X-TripSathi", "1")
                    vault.readSession()?.let { cookie("tripsathi_session", it) }
                    if (path.startsWith("auth/google") || body?.containsKey("credential") == true) {
                        challenge?.let { cookie("tripsathi_google", it) }
                    }
                }
                if (body != null) {
                    contentType(ContentType.Application.Json)
                    setBody(body.toString())
                }
            }
        } catch (e: CancellationException) {
            throw e
        } catch (_: Exception) {
            throw Problem(0, "Can’t reach TripSathi. Check your connection and try again.")
        }
        if (auth) response.headers.getAll(HttpHeaders.SetCookie).orEmpty().forEach { header ->
            val pair = header.substringBefore(';')
            val value = pair.substringAfter('=').trim('"').ifBlank { null }
            when (pair.substringBefore('=')) {
                "tripsathi_session" -> vault.writeSession(value)
                "tripsathi_google" -> challenge = value
            }
        }
        val raw = response.bodyAsText()
        if (!response.status.isSuccess()) {
            val detail = runCatching { json.parseToJsonElement(raw).jsonObject["detail"]?.jsonPrimitive?.content }.getOrNull()
            throw Problem(response.status.value, detail ?: "TripSathi couldn’t complete the request. Please retry.")
        }
        return raw
    }
    suspend fun session(): Session = json.decodeFromString(call("auth/session"))
    suspend fun google(): Challenge = json.decodeFromString(call("auth/google/start", buildJsonObject {}))
    suspend fun rank(input: Trip): Suggestions = json.decodeFromString(
        call("recommendations", json.encodeToJsonElement(input.copy(destination_id = null)).jsonObject)
    )
    suspend fun plan(input: Request): Itinerary = json.decodeFromString(
        call("itineraries", json.encodeToJsonElement(input).jsonObject)
    )
    suspend fun save(trip: Itinerary) = call("auth/trips/" + trip.version, json.encodeToJsonElement(trip.request()).jsonObject)
    suspend fun saved(): List<Saved> = json.decodeFromString(call("auth/trips"))
    suspend fun trip(version: String) = json.decodeFromString<Itinerary>(call("auth/trips/$version")).copy(version = version)
}

data class OfflineTrip(val itinerary: Itinerary, val expires: Long)

class Repository(val api: TripApi, private val db: Store, val vault: Vault) {
    suspend fun catalog(key: String, refresh: Boolean, accept: suspend (Cached) -> Unit) {
        if (!refresh) db.cached(key)?.let { accept(it) }
        val row = Cached(key, api.call(key), nowMillis())
        accept(row)
        db.put(row)
    }

    suspend fun clearPrivate() {
        vault.clearDownloads()
        db.clearDownloads()
    }

    // A missing session (for example on day eight of a trek) does not imply a different owner.
    suspend fun reconcile(owner: String?, versions: Set<String>? = null): Set<String> {
        db.expire(nowMillis())
        val rows = db.downloads()
        if (owner != null && rows.any { it.owner != owner }) {
            clearPrivate()
            return emptySet()
        }
        if (owner != null && versions != null) {
            rows.filter { it.version !in versions }.forEach { db.forget(it.version) }
        }
        return db.downloads().map { it.version }.toSet()
    }

    suspend fun download(owner: String, trip: Itinerary) {
        require(owner.isNotBlank() && trip.saved_at != null && trip.version.isNotBlank())
        val data = json.encodeToString(trip).encodeToByteArray()
        db.put(Download(trip.version, owner, nowMillis() + RETENTION, vault.encrypt(data)))
    }

    suspend fun unlock(owner: String?): List<OfflineTrip> {
        reconcile(owner)
        return db.downloads().map { row ->
            val trip = json.decodeFromString<Itinerary>(vault.decrypt(row.bytes).decodeToString())
            require(row.version == trip.version)
            OfflineTrip(trip, row.expires)
        }
    }
    suspend fun forget(version: String) = db.forget(version)
}
