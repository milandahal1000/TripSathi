package com.tripsathi.app

import android.graphics.pdf.PdfRenderer
import android.os.ParcelFileDescriptor
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.v2.createAndroidComposeRule
import androidx.test.ext.junit.runners.AndroidJUnit4
import java.io.File
import java.util.UUID
import kotlinx.coroutines.runBlocking
import kotlinx.serialization.json.Json
import org.junit.*
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class TravelerFlowTest {
    @get:Rule val rule = createAndroidComposeRule<MainActivity>()

    @Before fun localOnly() {
        Assume.assumeTrue(BuildConfig.API_ORIGIN == "http://10.0.2.2:8000")
    }

    private fun waitFor(text: String) {
        rule.waitUntil(timeoutMillis = 30_000) { rule.onAllNodesWithText(text).fetchSemanticsNodes().isNotEmpty() }
    }
    private fun click(text: String) {
        waitFor(text)
        rule.onAllNodesWithText(text)[0].performScrollTo().performClick()
    }
    private fun field(index: Int, text: String) {
        rule.onAllNodes(hasSetTextAction())[index].performScrollTo().performTextReplacement(text)
    }
    private fun tab(text: String) {
        rule.onNodeWithText(text).performClick()
    }

    @Test fun planRegisterSaveReadRemoveAndDelete() {
        val password = "Aa1!" + UUID.randomUUID()
        waitFor("Explore")
        tab("Plan trip")
        waitFor("Travelers")
        repeat(2) { rule.onNodeWithContentDescription("More Travelers").performClick() }
        field(0, "60000")
        click("Nature")
        click("Wildlife")
        click("Find destinations")
        click("Plan this trip")
        waitFor("Day by day")
        waitFor("NPR 47,336–58,936")
        waitFor("NPR 1,064 left at the upper estimate")
        click("Use private car outbound")
        click("Undo change")
        waitFor("NPR 1,064 left at the upper estimate")
        click("Save plan")
        click("Create an account")
        waitFor("Full name")
        field(0, "Trip tester")
        field(1, "${UUID.randomUUID()}@example.com")
        field(2, password)
        field(3, password)
        rule.onAllNodesWithText("Create an account").onLast().performScrollTo().performClick()
        waitFor("Saved to your trips")
        tab("Saved")
        click("View trip")
        waitFor("Download for 30 days")
        tab("Saved")
        click("Remove saved trip")
        rule.onNodeWithText("Remove").performClick()
        waitFor("Your saved itineraries will appear here.")
        tab("Account")
        click("Delete account")
        waitFor("Current password")
        field(0, password)
        rule.onAllNodesWithText("Delete account").onLast().performScrollTo().performClick()
        rule.onNodeWithText("Delete permanently").performClick()
        waitFor("Signed out")
    }

    @Test fun seededCatalogWithTreksAndPaginatedPdf() {
        val context = rule.activity.applicationContext
        val api = TripApi(BuildConfig.API_ORIGIN, AndroidVault(context))
        val codec = Json { ignoreUnknownKeys = true; explicitNulls = false }
        val lengths = listOf(3, 3, 3, 3, 3, 2, 2, 2, 5, 11)
        runBlocking {
            lengths.forEachIndexed { index, days ->
                val id = "D" + (index + 1).toString().padStart(2, '0')
                val place = codec.decodeFromString<Destination>(api.call("destinations/$id"))
                val trip = api.plan(Trip(days = days, party_size = 4, budget_npr = 60000,
                    interests = listOf("nature", "wildlife")).request(id))
                Assert.assertEquals(place.name, trip.destination)
                Assert.assertEquals(days, trip.plan.days.size)
                if (id == "D02") {
                    val choice = trip.plan.nearby.flatMap { it.choices }.first { it.edit.action == "fit" }
                    val revised = api.plan(trip.request().copy(days = choice.days, stops = listOf(choice.edit)))
                    Assert.assertEquals(choice.summary, revised.plan.summary)
                    val without = revised.plan.nearby.first { it.id == choice.edit.place_id }.without!!
                    val restored = api.plan(revised.request().copy(days = without.days, stops = without.stops))
                    Assert.assertEquals(trip.version, restored.version)
                }
                if (id == "D10") {
                    val short = api.plan(trip.request().copy(days = 3))
                    Assert.assertEquals("unavailable", short.plan.summary.status)
                    Assert.assertTrue(short.plan.days.isEmpty())
                    Assert.assertTrue(trip.plan.summary.simulated)
                    val pdf = File(context.cacheDir, "trek.pdf")
                    try {
                        writePdf(pdf, trip)
                        PdfRenderer(ParcelFileDescriptor.open(pdf, ParcelFileDescriptor.MODE_READ_ONLY)).use {
                            Assert.assertTrue(it.pageCount > 1)
                        }
                    } finally { pdf.delete() }
                }
            }
        }
    }
}
