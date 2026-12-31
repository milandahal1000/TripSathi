package com.tripsathi.app

import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

internal val json = Json {
    ignoreUnknownKeys = true
    encodeDefaults = true
    explicitNulls = false
}

val interests = listOf("hiking", "trekking", "nature", "wildlife", "culture", "heritage", "pilgrimage", "adventure", "food")
fun String.label() = if (this == "food") "Local food" else replaceFirstChar { it.uppercase() }
fun Int.grouped() = toString().reversed().chunked(3).joinToString(",").reversed()
fun Int.npr() = "NPR " + grouped()
fun amount(low: Int?, high: Int?) = when {
    low == null || high == null -> "Quote needed"
    low == high -> low.npr()
    else -> low.npr() + "–" + high.grouped()
}

@Serializable data class Destination(
    val id: String, val name: String, val district: String, val hub: String, val description: String,
    val tags: List<String>, val access: String, val source_url: String? = null, val has_cover: Boolean = false,
    val planning_available: Boolean = false, val planning_note: String? = null,
    val activities: List<Price> = emptyList(), val transport: List<Price> = emptyList(),
    val stays_and_meals: List<Price> = emptyList(), val nearby_places: List<Place> = emptyList(),
)
@Serializable data class Place(val name: String, val access: String?, val travel_or_visit_time: String?, val source_url: String?)
@Serializable data class Simulation(
    val low: Int, val high: Int, val unit: String, val capacity: Int? = null,
    val rate_assumed: Boolean = false, val capacity_assumed: Boolean = false,
)
@Serializable data class Price(
    val name: String? = null, val route: String? = null, val mode: String? = null,
    val low: Int?, val high: Int?, val charge_unit: String, val visitor_category: String?,
    val notes: String?, val source_url: String?, val checked_on: String?, val travel_time: String? = null,
    val simulation: Simulation? = null,
)
@Serializable data class Edit(val place_id: String, val action: String, val ticket_id: String? = null)

@Serializable data class Trip(
    val origin: String = "Kathmandu", val days: Int = 3, val party_size: Int = 2, val budget_npr: Int = 0,
    val interests: List<String> = emptyList(), val preferences: String? = null,
    val destination_id: String? = null,
)
@Serializable data class Request(
    val days: Int, val party_size: Int, val budget_npr: Int, val interests: List<String>,
    val destination_id: String, val origin: String = "Kathmandu", val outbound: String = "default",
    val entry_id: String? = null, val early_buses: Boolean = false, val stops: List<Edit> = emptyList(),
)
fun Trip.request(id: String, previous: Request? = null): Request {
    val base = previous?.takeIf { it.destination_id == id }
    return Request(days, party_size, budget_npr, interests, id,
        outbound = base?.outbound ?: "default", early_buses = base?.early_buses ?: false,
        entry_id = base?.entry_id, stops = base?.takeIf { it.days == days }?.stops.orEmpty())
}
fun Request.draft() = Trip(origin, days, party_size, budget_npr, interests, destination_id = destination_id)

@Serializable data class Ranking(
    val id: String, val name: String, val description: String, val matched_interests: List<String>,
    val examples: List<String>, val score: Double? = null, val cosine: Double? = null,
    val scheduled_activities: List<String> = emptyList(), val missing_categories: List<String> = emptyList(),
    val scheduled_days: Int? = null, val activity_interests: List<String> = emptyList(),
    val components: Map<String, Double?> = emptyMap(),
)
@Serializable data class Rankings(
    val hybrid: List<Ranking> = emptyList(), val semantic: List<Ranking>? = null, val baseline: List<Ranking>,
)
@Serializable data class Suggestions(val rankings: Rankings, val estimates: Map<String, Estimate>, val warning: String? = null)
@Serializable data class Estimate(
    val status: String, val low: Int?, val high: Int?, val simulated: Boolean = false,
    val remaining: Int? = null, val shortfall: Int? = null, val possible_overrun: Int? = null,
    val per_person_low: Int? = null, val per_person_high: Int? = null, val reason: String? = null,
    val unresolved: List<String> = emptyList(), val catalog_subtotal: Subtotal? = null,
) {
    val label get() = when {
        status == "unavailable" -> "Timing unavailable"
        simulated -> "Simulated estimate"
        status == "within" -> "Within budget"
        status == "over" -> "Over budget"
        status == "range" -> "May exceed budget"
        else -> "Incomplete estimate"
    }
    val note get() = listOfNotNull(
        when {
            status == "unavailable" -> reason
            simulated -> "Includes assumed prices or capacities. Confirm before travel."
            status == "incomplete" -> "Missing prices are excluded from this subtotal."
            else -> null
        },
        when {
            shortfall != null && shortfall > 0 -> "At least " + shortfall.npr() + " over budget"
            possible_overrun != null && possible_overrun > 0 -> "Up to " + possible_overrun.npr() + " over budget"
            remaining != null && !simulated && status == "within" -> remaining.npr() + " left at the upper estimate"
            else -> null
        }
    ).joinToString(" ")
}
@Serializable data class Subtotal(val low: Int?, val high: Int?)
@Serializable data class Charge(
    val name: String, val quantity: Int?, val capacity: Int?, val unit: String?, val rate_low: Int?, val rate_high: Int?,
    val low: Int?, val high: Int?, val source_url: String?, val reason: String?, val checked_on: String?,
    val simulation: Simulation? = null,
)
@Serializable data class Category(
    val name: String, val lines: List<Charge>, val low: Int?, val high: Int?,
    val simulated: Boolean = false, val incomplete: Boolean = false,
)
@Serializable data class Event(
    val start: String, val end: String?, val kind: String, val name: String, val note: String = "",
    val leave_at: String? = null, val back_at: String? = null, val walk_minutes: Int? = null,
    val visit_minutes: Int? = null, val source_url: String? = null, val permit_url: String? = null,
)
@Serializable data class Day(
    val day: Int, val title: String, val events: List<Event>, val low: Int?, val high: Int?,
    val incomplete: Boolean = false, val simulated: Boolean = false,
)
@Serializable data class Choice(
    val edit: Edit, val days: Int, val day: Day, val summary: Estimate, val replaces: String?,
    val missing: List<String> = emptyList(), val delta: Subtotal, val start: String, val end: String,
)
@Serializable data class Without(val days: Int, val stops: List<Edit>, val summary: Estimate)
@Serializable data class Nearby(
    val id: String, val name: String, val access: String, val choices: List<Choice>,
    val without: Without? = null, val reason: String? = null, val tickets: List<Ticket> = emptyList(),
)
@Serializable data class Ticket(val id: String, val name: String, val price: Int?)
@Serializable data class Rate(val id: String, val category: String)
@Serializable data class Alternative(val id: String, val name: String, val summary: Estimate, val early_buses: Boolean, val shared: List<String>)
@Serializable data class Cheaper(val summary: Estimate, val saving: Int, val out: String, val back: String)
@Serializable data class Help(val cheaper: Cheaper?, val alternatives: List<Alternative> = emptyList())
@Serializable data class Plan(
    val days: List<Day>, val summary: Estimate, val charges: List<Category>, val nearby: List<Nearby> = emptyList(),
    val budget_help: Help? = null, val can_switch: Boolean = false, val car: Boolean = false,
    val entry_options: List<Rate> = emptyList(),
)
@Serializable data class Itinerary(
    val destination: String, val destination_id: String, val days: Int, val party_size: Int, val budget_npr: Int,
    val interests: List<String>, val version: String = "", val plan: Plan, val warning: String? = null,
    val saved_at: String? = null, val origin: String = "Kathmandu", val entry_id: String? = null,
    val early_buses: Boolean = false, val outbound: String = "default", val stops: List<Edit> = emptyList(),
) {
    fun request() = Request(days, party_size, budget_npr, interests, destination_id, origin, outbound, entry_id, early_buses, stops)
    fun card() = Saved(version, destination, destination_id, saved_at.orEmpty(), days, party_size, plan.summary)
}
@Serializable data class Saved(
    val version: String, val destination: String, val destination_id: String, val saved_at: String,
    val days: Int, val party_size: Int, val summary: Estimate,
)
@Serializable data class User(val name: String, val email: String, val google: Boolean, val has_password: Boolean)
@Serializable data class Session(val user: User? = null, val account_id: String? = null, val google_enabled: Boolean = false)
@Serializable data class Challenge(val client_id: String, val nonce: String)
