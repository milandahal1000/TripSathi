package com.tripsathi.app

import android.graphics.*
import android.graphics.pdf.PdfDocument
import java.io.File

// Render text a line at a time so long titles, notes and tall trekking days flow across pages.
fun writePdf(file: File, trip: Itinerary) {
    val green = Color.rgb(25, 70, 52)
    val ink = Color.rgb(38, 52, 44)
    val accent = Color.rgb(145, 64, 31)
    val paint = Paint(Paint.ANTI_ALIAS_FLAG)
    val pdf = PdfDocument()
    var page: PdfDocument.Page? = null
    var y = 0f
    var number = 0
    fun finish() {
        page?.let { pdf.finishPage(it) }
        page = null
    }
    fun newPage() {
        finish()
        val sheet = pdf.startPage(PdfDocument.PageInfo.Builder(595, 842, ++number).create())
        page = sheet
        paint.typeface = Typeface.create(Typeface.SERIF, Typeface.BOLD)
        paint.textSize = 19f
        paint.color = green
        sheet.canvas.drawText("TripSathi", 40f, 43f, paint)
        paint.textSize = 10f
        paint.typeface = Typeface.DEFAULT
        sheet.canvas.drawText("NEPAL    /    TRIP PLANNER", 428f, 43f, paint)
        sheet.canvas.drawLine(40f, 55f, 555f, 55f, paint)
        sheet.canvas.drawText("Nepal time  ·  Confirm prices, schedules and permits before travel.", 40f, 816f, paint)
        sheet.canvas.drawText("Page $number", 514f, 816f, paint)
        y = 83f
    }
    fun line(value: String, size: Int = 11, bold: Boolean = false, tint: Int = ink) {
        val height = size * 1.42f
        if (bold && y + 40 > 790) newPage()
        for (paragraph in value.lines()) {
            var rest = paragraph.trim()
            while (rest.isNotEmpty()) {
                if (y + height > 799f) newPage()
                paint.textSize = size.toFloat()
                paint.color = tint
                paint.typeface = if (bold) Typeface.DEFAULT_BOLD else Typeface.DEFAULT
                val max = paint.breakText(rest, true, 514f, null).coerceAtLeast(1)
                val cut = if (max >= rest.length) rest.length else rest.lastIndexOf(' ', max).takeIf { it > 0 } ?: max
                page!!.canvas.drawText(rest.substring(0, cut), 40f, y, paint)
                rest = rest.substring(cut).trimStart()
                y += height
            }
        }
        y += 3f
    }
    try {
        newPage()
        line(trip.destination, 23, true, green)
        line("${trip.origin} round trip  ·  ${trip.days} days  ·  ${trip.party_size} travelers  ·  ${trip.budget_npr.npr()} budget")
        trip.saved_at?.let { line("Snapshot saved " + it.take(10)) }
        trip.warning?.let { line(it, tint = accent) }
        val total = trip.plan.summary
        line(total.label + "  ·  " + amount(total.low, total.high), 15, true, green)
        line(total.note, tint = accent)
        if (total.unresolved.isNotEmpty()) line("Still missing · " + total.unresolved.joinToString(), tint = accent)
        if (total.per_person_low != null) line("Per traveler · " + amount(total.per_person_low, total.per_person_high))
        trip.plan.days.forEach { day ->
            y += 9
            line("Day ${day.day}   ${day.title}", 15, true, green)
            line(amount(day.low, day.high) + if (day.simulated) "  ·  Includes simulated costs" else if (day.incomplete) "  ·  Known costs only" else "")
            day.events.forEach { event ->
                line(listOfNotNull(event.start, event.end).joinToString(" – ") + "    " + event.name, bold = true)
                event.leave_at?.let { line("Leave at $it · Back at " + event.back_at.orEmpty()) }
                if (event.note.isNotBlank()) line(event.note)
                event.permit_url?.let { line(it, 9, tint = green) }
                event.source_url?.let { line(it, 9, tint = green) }
            }
        }
        // Keep ordinary budgets on one sheet, even when the timeline nearly fills a page.
        val estimatedHeight = 112 + trip.plan.charges.sumOf { 40 + 62 * it.lines.size }
        if (y + estimatedHeight > 790f && y > 125f) newPage() else y += 10
        line("Group budget breakdown", 19, true, green)
        line(trip.destination + "  ·  " + trip.party_size + " travelers  ·  " + trip.budget_npr.npr() + " budget")
        line(total.label + "  ·  " + amount(total.low, total.high), 13, true, green)
        if (total.simulated || total.status == "incomplete") line(total.note, tint = accent)
        trip.plan.charges.forEach { category ->
            y += 9f
            if (y + 84f > 790f) newPage()
            line(category.name + "    " + amount(category.low, category.high), 13, true, green)
            category.lines.forEach { row ->
                if (y + 55f > 790f) newPage()
                val quantity = row.quantity?.let { "$it × " + amount(row.rate_low, row.rate_high) + "  ·  " }.orEmpty()
                line(row.name + "  ·  " + quantity + amount(row.low, row.high) +
                    if (row.simulation != null) "  (simulated)" else "")
                val basis = listOfNotNull(row.unit, row.capacity?.let { "Capacity $it" },
                    row.checked_on?.let { "Checked $it" }).joinToString("  ·  ")
                if (basis.isNotBlank()) line(basis, 10)
                row.reason?.let { line(it, 10, tint = accent) }
                row.source_url?.let { line(it, 9, tint = green) }
                y += 4f
            }
        }
        finish()
        file.outputStream().use(pdf::writeTo)
    } finally {
        finish()
        pdf.close()
    }
}
