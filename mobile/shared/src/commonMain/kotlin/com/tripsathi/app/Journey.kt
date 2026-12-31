package com.tripsathi.app

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.*
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.*
import com.tripsathi.resources.*
import org.jetbrains.compose.resources.stringResource

@Composable internal fun Budget(value: Estimate) {
    val safe = value.status == "within" && !value.simulated
    Surface(shape = RoundedCornerShape(16.dp),
        color = if (safe) palette.primaryContainer else palette.secondaryContainer) {
        Column(Modifier.fillMaxWidth().padding(15.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
            Text(value.label, fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
            if (value.status != "unavailable") Text(amount(value.low, value.high), fontSize = 21.sp, fontWeight = FontWeight.Bold)
            if (value.note.isNotBlank()) Text(value.note, style = MaterialTheme.typography.bodyMedium)
            value.catalog_subtotal?.let {
                Text("Catalog subtotal · " + amount(it.low, it.high), style = MaterialTheme.typography.bodyMedium)
            }
            if (value.unresolved.isNotEmpty()) Text("Still to confirm · " + value.unresolved.joinToString(), style = MaterialTheme.typography.bodyMedium)
        }
    }
}

@Composable private fun Timeline(day: Day) {
    Panel {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Box(Modifier.size(44.dp).background(palette.primaryContainer, CircleShape), contentAlignment = Alignment.Center) {
                Text(day.day.toString(), color = palette.primary, fontWeight = FontWeight.Bold)
            }
            Column {
                Label("Day " + day.day)
                Text(day.title, style = MaterialTheme.typography.titleMedium)
            }
        }
        HorizontalDivider()
        day.events.forEach { event ->
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Column(Modifier.width(58.dp)) {
                    Text(event.start, color = palette.primary, fontWeight = FontWeight.SemiBold)
                    event.end?.let { Caption(it) }
                }
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(event.name, fontWeight = FontWeight.SemiBold)
                    if (event.note.isNotBlank()) Caption(event.note)
                    event.leave_at?.let { Caption("Leave at $it · " + (event.walk_minutes ?: 0) + " min walk") }
                    event.visit_minutes?.let { Caption("Visit · $it min") }
                    event.back_at?.let { Caption("Back at $it") }
                    Source(event.source_url, stringResource(Res.string.route_timing))
                    Source(event.permit_url, stringResource(Res.string.permits))
                }
            }
        }
        HorizontalDivider()
        Caption((if (day.simulated) stringResource(Res.string.includes_simulated_costs) else if (day.incomplete) stringResource(Res.string.known_costs) else stringResource(Res.string.daily_cost)) +
            " · " + amount(day.low, day.high))
    }
}

@Composable private fun Charges(trip: Itinerary) {
    val plan = trip.plan
    Heading(stringResource(Res.string.budget))
    val total = plan.summary
    if (total.per_person_low != null) Caption("Per person · " + amount(total.per_person_low, total.per_person_high))
    plan.charges.forEach { category ->
        Fold(category.name + " · " + amount(category.low, category.high)) {
            if (category.incomplete || category.simulated)
                Notice(if (category.simulated) stringResource(Res.string.includes_simulated_costs) else stringResource(Res.string.known_prices_only), true)
            category.lines.forEach { line ->
                Text(line.name, fontWeight = FontWeight.Bold)
                Caption(listOfNotNull(line.quantity?.let { "$it × " + amount(line.rate_low, line.rate_high) }, line.unit,
                    line.capacity?.let { "Capacity $it" }).joinToString(" · "))
                Text(amount(line.low, line.high), color = palette.primary)
                line.reason?.let { Caption(it) }
                line.simulation?.let {
                    Notice("Simulated · " + listOfNotNull(if (it.rate_assumed) stringResource(Res.string.assumed_rate) else null,
                        if (it.capacity_assumed) stringResource(Res.string.assumed_capacity) else null).joinToString(" and "), true)
                }
                Source(line.source_url, line.checked_on?.let { "Checked $it" } ?: stringResource(Res.string.source))
                HorizontalDivider()
            }
        }
    }
}

@Composable private fun Options(trip: Itinerary) {
    val app = vm
    val plan = trip.plan
    val req = trip.request()
    if (plan.entry_options.isNotEmpty()) Fold(stringResource(Res.string.group_entry_fee), trip.entry_id == null) {
        Caption(stringResource(Res.string.entry_help))
        (listOf(Rate("", stringResource(Res.string.mixed_group_or_unsure))) + plan.entry_options).forEach { rate ->
            val id = rate.id.ifEmpty { null }
            FilterChip(id == trip.entry_id, { app.build(req.copy(entry_id = id)) }, { Text(rate.category) }, enabled = !state.busy)
        }
    }
    if (plan.can_switch || plan.car) Action(if (plan.car) stringResource(Res.string.use_bus_outbound) else stringResource(Res.string.use_private_car_outbound), secondary = true) {
        app.build(req.copy(outbound = if (plan.car) "default" else "private_car", early_buses = false))
    }
    if (trip.early_buses) Link(stringResource(Res.string.restore_regular_buses)) { app.build(req.copy(early_buses = false)) }
    if (plan.nearby.isNotEmpty()) Action(stringResource(Res.string.nearby), secondary = true) { app.go("nearby") }
    trip.stops.forEach { stop ->
        val place = plan.nearby.firstOrNull { it.id == stop.place_id }
        val without = place?.without
        Panel {
            Label(stringResource(Res.string.added_stop))
            Text(place?.name ?: stop.place_id)
            if (without != null) Caption("Without this stop · ${without.days} days · " + amount(without.summary.low, without.summary.high))
            Link(stringResource(Res.string.remove_stop)) {
                app.build(req.copy(days = without?.days ?: (trip.days - if (stop.action == "extend") 1 else 0),
                    stops = without?.stops ?: trip.stops.filterNot { it.place_id == stop.place_id }))
            }
        }
    }
    plan.budget_help?.let { help ->
        Fold(stringResource(Res.string.budget_options), true) {
            val lower = help.cheaper
            if (lower != null && !lower.summary.simulated) {
                Text("Earlier buses · Save " + lower.saving.npr(), fontWeight = FontWeight.Bold)
                Caption("Out ${lower.out} · Return ${lower.back}")
                Budget(lower.summary)
                Action(stringResource(Res.string.use_earlier_buses)) { app.build(req.copy(outbound = "default", early_buses = true)) }
            } else Caption(stringResource(Res.string.no_cheaper_transit))
            help.alternatives.filter { !it.summary.simulated && it.summary.status == "within" }.forEach { alt ->
                Text(alt.name, fontWeight = FontWeight.Bold)
                Caption(alt.shared.joinToString(" · ") { it.label() })
                Budget(alt.summary)
                Link("Plan " + alt.name) { app.build(req.draft().request(alt.id).copy(early_buses = alt.early_buses)) }
            }
        }
    }
}

@Composable internal fun ItineraryPage(saved: Boolean) {
    val app = vm
    val s = state
    val platform = device
    val trip = (if (saved) s.snapshot else s.active) ?: return
    val plan = trip.plan
    val canSave = s.saved.none { it.version == trip.version }
    key(trip.version) {
        Page {
            val place = s.places.firstOrNull { it.id == trip.destination_id }
            Photo(trip.destination_id, Modifier.fillMaxWidth().height(164.dp).clip(rounded), place?.has_cover == true)
            Label(if (saved) "Saved plan · " + trip.saved_at.orEmpty().take(10) else stringResource(Res.string.your_itinerary))
            Heading(trip.destination, true)
            Caption("From ${trip.origin} · ${trip.days} days · ${trip.party_size} travelers · ${trip.budget_npr.npr()} budget")
            trip.warning?.let { Notice(it, true) }
            if (saved) Notice(stringResource(Res.string.saved_prices_warning))
            Budget(plan.summary)
            if (!saved) {
                if (plan.days.isNotEmpty()) {
                    if (canSave) Action(stringResource(Res.string.save_plan), click = app::save)
                    else Link(stringResource(Res.string.view_saved_trips)) { app.tab("saved") }
                }
                s.previous?.let {
                    Caption("Previous estimate · " + it.plan.summary.label + " · " + amount(it.plan.summary.low, it.plan.summary.high))
                }
                FlowRow(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Link(stringResource(Res.string.edit_trip)) { app.editDraft(trip.request().draft()); app.go("plan") }
                    if (s.previous != null) Link(stringResource(Res.string.undo_change), app::undo)
                    Link(stringResource(Res.string.start_over), app::startOver)
                }
                Options(trip)
            } else if (!s.offlineView) {
                Action(if (trip.version in s.downloaded) stringResource(Res.string.renew_offline_copy) else stringResource(Res.string.download)) {
                    app.download(platform, trip.version)
                }
            }
            if (plan.days.isNotEmpty()) {
                Charges(trip)
                Heading(stringResource(Res.string.day_by_day))
                Caption(stringResource(Res.string.nepal_time_hint))
                plan.days.forEach { Timeline(it) }
                Action(stringResource(Res.string.share_pdf)) { platform.export(trip, true) }
                Action(stringResource(Res.string.save_pdf), secondary = true) { platform.export(trip, false) }
                Caption(stringResource(Res.string.pdf_retention))
            }
        }
    }
}

@Composable internal fun NearbyPage() {
    val app = vm
    val trip = state.active ?: return
    Page {
        Heading(stringResource(Res.string.nearby), true)
        Caption(stringResource(Res.string.preview_stop))
        trip.plan.nearby.forEach { place ->
            Heading(place.name)
            Caption(place.access)
            place.reason?.let { Caption(it) }
            place.choices.forEach { choice ->
                val ticket = place.tickets.find { it.id == choice.edit.ticket_id }
                Fold(choice.edit.action.label() + " · Day " + choice.day.day + (ticket?.let { " · " + it.name } ?: "")) {
                    Caption("${choice.days} days · ${choice.start}–${choice.end}")
                    choice.replaces?.let { Caption("Replaces $it") }
                    ticket?.let { Caption(it.price?.npr() ?: stringResource(Res.string.ticket_requires_a_quote)) }
                    choice.day.events.forEach { Caption(it.start + "   " + it.name) }
                    Budget(choice.summary)
                    if (choice.missing.isNotEmpty()) Caption("Confirm " + choice.missing.joinToString())
                    Action(stringResource(Res.string.apply_this_change)) {
                        app.build(trip.request().copy(days = choice.days, stops = trip.stops + choice.edit))
                    }
                }
            }
        }
    }
}

@Composable internal fun SavedTrips(offline: Boolean) {
    val app = vm
    val s = state
    val platform = device
    var remove by remember { mutableStateOf<Saved?>(null) }
    Page(if (offline) null else app::refreshAccount, s.refreshing) {
        Heading(stringResource(if (offline) Res.string.downloads else Res.string.saved_trips), true)
        if (offline) Notice(stringResource(Res.string.offline_warning))
        else {
            if (s.downloaded.isNotEmpty()) {
                Panel {
                    MenuLine("Unlock offline trips · " + s.downloaded.size, Icons.Default.Lock) { app.unlock(platform) }
                    Caption(stringResource(Res.string.offline_retention))
                }
            }
            if (s.refreshing && s.saved.isEmpty()) {
                Loading()
            } else if (s.user == null) {
                Caption(stringResource(Res.string.saved_sign_in))
                Action(stringResource(Res.string.sign_in)) { app.loginPage(false) }
            } else if (s.saved.isEmpty() && !s.busy) {
                Caption(stringResource(Res.string.saved_empty))
                Action(stringResource(Res.string.plan_a_trip)) { app.tab("plan") }
            }
        }
        val rows = if (offline) s.unlocked.map { it.itinerary.card() } else s.saved
        rows.forEach { row ->
            val local = s.unlocked.find { it.itinerary.version == row.version }
            Panel {
                Photo(row.destination_id, Modifier.fillMaxWidth().height(135.dp).clip(rounded),
                    s.places.any { it.id == row.destination_id && it.has_cover })
                Heading(row.destination)
                Caption("${row.days} days · ${row.party_size} travelers · Saved " + row.saved_at.take(10))
                Budget(row.summary)
                if (offline && local != null) {
                    Caption("Expires " + kotlin.time.Instant.fromEpochMilliseconds(local.expires).toString().take(10) + " (UTC)")
                    Action(stringResource(Res.string.open_offline)) { app.openOffline(local) }
                } else {
                    Action(stringResource(Res.string.view_trip)) { app.openSaved(row.version) }
                    if (row.version !in s.downloaded) {
                        Link(stringResource(Res.string.download)) { app.download(platform, row.version) }
                    }
                }
                if (row.version in s.downloaded) Link(stringResource(Res.string.remove_offline_copy)) { app.removeDownload(row.version) }
                if (!offline) Link(stringResource(Res.string.remove_saved_trip)) { remove = row }
            }
        }
    }
    remove?.let { row ->
        Confirm(stringResource(Res.string.remove_saved_trip_description), "Remove " + row.destination + " and its offline copy?", stringResource(Res.string.remove),
            dismiss = { remove = null }) { app.remove(row.version) }
    }
}

@Composable internal fun Confirm(title: String, detail: String, yes: String, dismiss: () -> Unit, confirm: () -> Unit) {
    AlertDialog(onDismissRequest = dismiss, title = { Text(title) }, text = { Text(detail) },
        dismissButton = { TextButton(onClick = dismiss) { Text(stringResource(Res.string.cancel)) } },
        confirmButton = { TextButton(onClick = { dismiss(); confirm() }) { Text(yes) } })
}
