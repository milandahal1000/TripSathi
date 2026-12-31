package com.tripsathi.app

import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowForward
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.*
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.*
import com.tripsathi.resources.*
import org.jetbrains.compose.resources.stringResource

@Composable internal fun Explore(catalog: Boolean) {
    val app = vm
    val s = state
    var search by rememberSaveable { mutableStateOf("") }
    var tag by rememberSaveable { mutableStateOf("") }
    val rows = s.places.filter {
        (tag.isEmpty() || tag in it.tags) && listOf(it.name, it.district, it.hub, it.description, it.tags.joinToString(" "))
            .any { field -> field.contains(search.trim(), true) }
    }
    Page({ app.loadPlaces(true) }, s.loading && s.places.isNotEmpty()) {
        if (!catalog) {
            Box(Modifier.fillMaxWidth().heightIn(min = 260.dp).clip(rounded)) {
                Photo(null, Modifier.matchParentSize())
                Box(Modifier.matchParentSize().background(Brush.verticalGradient(listOf(Color.Transparent,
                    Color(0x44152B20), Color(0xEB0A271E)))))
                Column(Modifier.align(Alignment.BottomStart).padding(22.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                    Text(stringResource(Res.string.nepal_travel_planner), color = Color.White, letterSpacing = 1.7.sp, fontWeight = FontWeight.Bold, fontSize = 11.sp)
                    Text(stringResource(Res.string.welcome), color = Color.White,
                        style = MaterialTheme.typography.headlineLarge.copy(fontSize = 44.sp, lineHeight = 47.sp))
                    Button(onClick = { app.tab("plan") }, colors = ButtonDefaults.buttonColors(Color(0xffFAF5EB), Color(0xff183E30))) {
                        Text(stringResource(Res.string.plan_a_trip))
                        Spacer(Modifier.width(8.dp))
                        Icon(Icons.AutoMirrored.Filled.ArrowForward, null, Modifier.size(18.dp))
                    }
                }
            }
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
                Heading(stringResource(Res.string.discover))
                Link(stringResource(Res.string.see_all)) { app.go("catalog") }
            }
        } else Heading(stringResource(Res.string.destinations), true)
        if (s.stale) {
            Notice(if (s.places.isEmpty()) stringResource(Res.string.connect_to_load_destinations) else stringResource(Res.string.showing_cached_places), true)
            Link(stringResource(Res.string.retry)) { app.loadPlaces(true) }
        }
        OutlinedTextField(search, { search = it }, modifier = Modifier.fillMaxWidth(), singleLine = true,
            shape = RoundedCornerShape(16.dp), leadingIcon = { Icon(Icons.Default.Search, null) },
            placeholder = { Text(stringResource(Res.string.search)) },
            trailingIcon = { if (search.isNotEmpty()) IconButton(onClick = { search = "" }) { Icon(Icons.Default.Close, stringResource(Res.string.clear_search)) } })
        Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            (listOf("") + interests).forEach { key ->
                FilterChip(selected = tag == key, onClick = { tag = if (tag == key) "" else key },
                    label = { Text(key.ifBlank { stringResource(Res.string.all) }.label()) }, shape = RoundedCornerShape(24.dp),
                    colors = FilterChipDefaults.filterChipColors(selectedContainerColor = palette.primary, selectedLabelColor = palette.onPrimary))
            }
        }
        if (s.loading && rows.isEmpty()) Loading()
        else if (rows.isEmpty() && s.places.isNotEmpty()) Caption(stringResource(Res.string.search_empty))
        BoxWithConstraints(Modifier.fillMaxWidth()) {
            val columns = when { maxWidth >= 650.dp -> 3; maxWidth >= 308.dp -> 2; else -> 1 }
            Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
                rows.chunked(columns).forEach { group ->
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        group.forEach { p ->
                            val name = p.name.substringBefore(" · ")
                            Column(Modifier.weight(1f).clip(rounded).background(palette.surfaceContainer)
                                .border(1.dp, palette.outlineVariant, rounded).clickable { app.detail(p.id) }) {
                                Photo(p.id, Modifier.fillMaxWidth().height(if (columns == 1) 172.dp else 132.dp), p.has_cover)
                                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                    Text(name, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                    Text(p.tags.take(2).joinToString(" · ") { it.label() }, style = MaterialTheme.typography.bodyMedium,
                                        fontSize = 12.sp, color = palette.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                }
                            }
                        }
                        repeat(columns - group.size) { Spacer(Modifier.weight(1f)) }
                    }
                }
            }
        }
    }
}

@Composable internal fun Details() {
    val app = vm
    val d = state.detail
    Page {
        if (d == null) {
            Heading(stringResource(Res.string.destination_unavailable))
            Action(stringResource(Res.string.browse_destinations)) { app.tab("explore") }
            return@Page
        }
        Photo(d.id, Modifier.fillMaxWidth().height(222.dp).clip(rounded), d.has_cover)
        Label(d.district + "  ·  Nepal")
        Heading(d.name, true)
        Text(d.description)
        if (d.planning_available) Action(stringResource(Res.string.plan_a_trip_here)) { app.choose(d.id) }
        d.planning_note?.let { Notice(it) }
        Panel {
            Heading(stringResource(Res.string.getting_there))
            Text(d.access)
            Source(d.source_url)
        }
        listOf(stringResource(Res.string.activities) to d.activities, stringResource(Res.string.transport) to d.transport, stringResource(Res.string.stays_meals) to d.stays_and_meals).forEach { (label, prices) ->
            if (prices.isNotEmpty()) Fold(label + " · " + prices.size) {
                prices.forEach { p ->
                    Text(p.name ?: listOfNotNull(p.mode, p.route).joinToString(" · "), fontWeight = FontWeight.Bold)
                    Caption(listOfNotNull(p.visitor_category, p.charge_unit, p.travel_time).joinToString(" · "))
                    Text(amount(p.low, p.high), color = palette.primary)
                    p.simulation?.let { Notice("Simulated · " + amount(it.low, it.high) + " · " + it.unit, true) }
                    p.notes?.let { Caption(it) }
                    Source(p.source_url, "Source · " + p.checked_on.orEmpty())
                    HorizontalDivider()
                }
            }
        }
        if (d.nearby_places.isNotEmpty()) Fold(stringResource(Res.string.nearby_places)) {
            d.nearby_places.forEach {
                Text(it.name, fontWeight = FontWeight.Bold)
                Caption(listOfNotNull(it.access, it.travel_or_visit_time).joinToString(" · "))
                Source(it.source_url)
            }
        }
        if (d.activities.isEmpty() && d.transport.isEmpty()) Link(stringResource(Res.string.reload_details)) { app.detail(d.id) }
    }
}

@Composable internal fun Fold(title: String, open: Boolean = false, content: @Composable ColumnScope.() -> Unit) {
    var expanded by rememberSaveable(title) { mutableStateOf(open) }
    Panel {
        Row(Modifier.fillMaxWidth().heightIn(min = 44.dp).clickable { expanded = !expanded }, verticalAlignment = Alignment.CenterVertically) {
            Text(title, Modifier.weight(1f), style = MaterialTheme.typography.titleMedium)
            Icon(if (expanded) Icons.Default.KeyboardArrowUp else Icons.Default.KeyboardArrowDown, if (expanded) stringResource(Res.string.collapse) else stringResource(Res.string.expand))
        }
        if (expanded) content()
    }
}

@Composable private fun Stepper(title: String, value: Int, limit: Int, update: (Int) -> Unit) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Text(title, Modifier.weight(1f), fontWeight = FontWeight.Medium)
        val less = "Fewer " + title
        OutlinedIconButton(onClick = { update(value - 1) }, enabled = value > 1,
            modifier = Modifier.semantics { contentDescription = less }) { Text("−", fontSize = 22.sp) }
        Box(Modifier.width(40.dp), contentAlignment = Alignment.Center) { Text(value.toString(), fontWeight = FontWeight.Bold) }
        OutlinedIconButton(onClick = { update(value + 1) }, enabled = value < limit) { Icon(Icons.Default.Add, "More " + title) }
    }
}

@Composable internal fun PlanForm() {
    val s = state
    val app = vm
    val trip = s.draft
    val target = s.places.find { it.id == trip.destination_id }
    Page {
        Heading(stringResource(Res.string.plan_your_trip), true)
        Caption(stringResource(Res.string.round_trip))
        if (s.active != null || s.suggestions != null) {
            Panel {
                if (s.active != null) MenuLine("Current itinerary · " + s.active.destination.substringBefore(" · "), Icons.Default.DateRange) { app.go("itinerary") }
                if (s.suggestions != null) MenuLine(stringResource(Res.string.previous_matches), Icons.Default.Star) { app.go("matches") }
                Link(stringResource(Res.string.start_over)) { app.startOver() }
            }
        }
        if (target != null) {
            Notice("Destination · " + target.name)
            Link(stringResource(Res.string.compare_other_destinations)) { app.choose(null) }
        }
        Panel {
            Stepper(stringResource(Res.string.days), trip.days, 30) { app.editDraft(trip.copy(days = it)) }
            Stepper(stringResource(Res.string.travelers), trip.party_size, 20) { app.editDraft(trip.copy(party_size = it)) }
            OutlinedTextField(if (trip.budget_npr == 0) "" else trip.budget_npr.toString(), { next ->
                if (next.all { it in '0'..'9' } && next.length <= 8) app.editDraft(trip.copy(budget_npr = next.toIntOrNull() ?: 0))
            }, Modifier.fillMaxWidth(), label = { Text(stringResource(Res.string.total_budget_npr)) }, singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), isError = trip.budget_npr > 10000000)
            Caption(stringResource(Res.string.group_budget_hint))
        }
        Text(stringResource(Res.string.what_do_you_enjoy), style = MaterialTheme.typography.titleMedium)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            interests.forEach { tag ->
                val selected = tag in trip.interests
                FilterChip(selected, { app.editDraft(trip.copy(interests = if (selected) trip.interests - tag else trip.interests + tag)) },
                    label = { Text(tag.label()) }, shape = RoundedCornerShape(24.dp))
            }
        }
        if (trip.destination_id == null) OutlinedTextField(trip.preferences.orEmpty(), {
            if (it.length <= 300) app.editDraft(trip.copy(preferences = it))
        }, Modifier.fillMaxWidth(), label = { Text(stringResource(Res.string.optional_note_in_english)) },
            supportingText = { Text("For matching only · " + trip.preferences.orEmpty().length + "/300") }, minLines = 2)
        if (trip.interests.isEmpty()) Caption(stringResource(Res.string.choose_at_least_one_interest))
        Action(stringResource(if (trip.destination_id == null) Res.string.find_destinations else Res.string.build_itinerary),
            trip.budget_npr in 1..10_000_000 && trip.interests.isNotEmpty(), click = app::submit)
    }
}

@Composable internal fun Matches() {
    val s = state
    val app = vm
    val result = s.suggestions ?: return
    val input = s.matchesFor ?: return
    val tabs = listOf(stringResource(Res.string.best_match) to result.rankings.hybrid, stringResource(Res.string.ai_match) to result.rankings.semantic,
        stringResource(Res.string.shared_interests) to result.rankings.baseline)
    var method by rememberSaveable { mutableStateOf(0) }
    val matches = tabs[method].second.orEmpty().filter {
        (method != 2 || it.matched_interests.isNotEmpty()) && result.estimates[it.id]?.status != "unavailable"
    }
    Page {
        Heading(stringResource(Res.string.your_matches), true)
        Caption("${input.days} days · ${input.party_size} travelers · ${input.budget_npr.npr()}")
        Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            tabs.forEachIndexed { index, pair ->
                FilterChip(index == method, { method = index }, label = { Text(pair.first) }, enabled = pair.second != null)
            }
        }
        if (result.rankings.semantic == null) Caption(stringResource(Res.string.ai_unavailable))
        Caption(when (method) {
            0 -> stringResource(Res.string.ranking_best)
            1 -> stringResource(Res.string.ranking_semantic)
            else -> stringResource(Res.string.ranking_interests)
        })
        result.warning?.let { Notice(it, true) }
        if (matches.isEmpty()) Notice(stringResource(Res.string.matches_empty))
        matches.forEachIndexed { i, match ->
            Panel {
                Photo(match.id, Modifier.fillMaxWidth().height(155.dp).clip(rounded).clickable { app.detail(match.id) },
                    s.places.any { it.id == match.id && it.has_cover })
                Label("#${i + 1}  ·  " + tabs[method].first)
                Heading(match.name)
                Caption(match.description)
                val matched = (match.matched_interests + match.activity_interests).distinct()
                if (matched.isNotEmpty()) Text("Matches " + matched.joinToString(" · ") { it.label() })
                match.scheduled_days?.let { scheduled ->
                    if (scheduled < input.days) Caption("Days without scheduled activities · " + (input.days - scheduled))
                }
                (match.scheduled_activities.ifEmpty { match.examples }).take(3).forEach { Caption("• " + it) }
                if (match.missing_categories.isNotEmpty()) Caption("Confirm prices for " + match.missing_categories.joinToString())
                result.estimates[match.id]?.let { Budget(it) }
                Action(stringResource(Res.string.plan_this_trip)) { app.build(input.request(match.id)) }
                Link(stringResource(Res.string.view_destination)) { app.detail(match.id) }
            }
        }
        Action(stringResource(Res.string.edit_trip), secondary = true) { app.choose(null) }
    }
}
