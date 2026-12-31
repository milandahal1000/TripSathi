package com.tripsathi.app

import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.*
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.*
import androidx.compose.ui.*
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.*
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.*
import androidx.navigation3.runtime.NavEntry
import androidx.navigation3.ui.NavDisplay
import coil3.compose.AsyncImage
import com.tripsathi.resources.*
import kotlinx.coroutines.delay
import org.jetbrains.compose.resources.*

internal val LocalPlanner = staticCompositionLocalOf<Planner> { error("Planner missing") }
internal val LocalScreen = compositionLocalOf<ScreenState> { error("State missing") }
internal val LocalDevice = staticCompositionLocalOf<Device> { error("Device missing") }
internal val vm @Composable get() = LocalPlanner.current
internal val state @Composable get() = LocalScreen.current
internal val device @Composable get() = LocalDevice.current
internal val palette @Composable get() = MaterialTheme.colorScheme
internal val rounded = RoundedCornerShape(20.dp)
private val light = lightColorScheme(
    primary = Color(0xff1E4D3A), onPrimary = Color.White,
    primaryContainer = Color(0xffE3F0E8), onPrimaryContainer = Color(0xff123426),
    surface = Color(0xffFBFAF7), background = Color(0xffFBFAF7), surfaceContainer = Color.White,
    surfaceVariant = Color(0xffEEEDE6), onSurface = Color(0xff182F26), onBackground = Color(0xff182F26),
    onSurfaceVariant = Color(0xff52675B), outlineVariant = Color(0xffD7E2DA), outline = Color(0xff708477),
    secondaryContainer = Color(0xffFCE9D9), onSecondaryContainer = Color(0xff804125),
    surfaceContainerHigh = Color(0xffF1F5EE), surfaceContainerHighest = Color(0xffE3EAE1),
    secondary = Color(0xff416354), onSecondary = Color.White,
)
private val dark = darkColorScheme(
    primary = Color(0xffABD8BD), onPrimary = Color(0xff102E22),
    primaryContainer = Color(0xff244D3B), onPrimaryContainer = Color(0xffDAF2E2),
    surface = Color(0xff101B16), background = Color(0xff101B16), surfaceContainer = Color(0xff1A2B22),
    surfaceVariant = Color(0xff22342D), onSurfaceVariant = Color(0xffBCCDC0),
    onSurface = Color(0xffECF2EA), onBackground = Color(0xffECF2EA), outlineVariant = Color(0xff354C41),
    secondaryContainer = Color(0xff56351F), onSecondaryContainer = Color(0xffFFDEC3),
    surfaceContainerHigh = Color(0xff243B30), surfaceContainerHighest = Color(0xff2B4538),
    secondary = Color(0xffD1E1CF), onSecondary = Color(0xff183326),
)

@Composable
fun TripSathi(planner: Planner, platform: Device) {
    val current by planner.state.collectAsState()
    val night = current.appearance == "Dark" || current.appearance == "System" && isSystemInDarkTheme()
    val serif = FontFamily(Font(Res.font.instrument_serif))
    val sans = FontFamily(Font(Res.font.dm_sans))
    val type = Typography(
        headlineLarge = TextStyle(fontFamily = serif, fontSize = 38.sp, lineHeight = 41.sp),
        headlineMedium = TextStyle(fontFamily = serif, fontSize = 29.sp, lineHeight = 33.sp),
        titleMedium = TextStyle(fontFamily = sans, fontWeight = FontWeight.SemiBold, fontSize = 17.sp),
        bodyLarge = TextStyle(fontFamily = sans, fontSize = 16.sp, lineHeight = 24.sp),
        bodyMedium = TextStyle(fontFamily = sans, fontSize = 14.sp, lineHeight = 21.sp),
        labelLarge = TextStyle(fontFamily = sans, fontWeight = FontWeight.SemiBold, fontSize = 15.sp)
    )
    LaunchedEffect(Unit) {
        while (true) {
            delay(60_000)
            planner.expireDownloads()
        }
    }
    CompositionLocalProvider(LocalPlanner provides planner, LocalScreen provides current, LocalDevice provides platform) {
        MaterialTheme(colorScheme = if (night) dark else light, typography = type) {
            Scaffold(
                topBar = { BrandBar() },
                bottomBar = { Tabs() },
            ) { padding ->
                Column(Modifier.padding(padding).fillMaxSize().imePadding(), horizontalAlignment = Alignment.CenterHorizontally) {
                    if (current.busy) LinearProgressIndicator(Modifier.fillMaxWidth())
                    val info = current.error ?: current.message
                    if (info != null) Row(
                        Modifier.fillMaxWidth().background(if (current.error != null) palette.secondaryContainer else palette.primaryContainer)
                            .padding(start = 18.dp, end = 6.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(info, Modifier.weight(1f).padding(vertical = 8.dp), color =
                            if (current.error != null) palette.onSecondaryContainer else palette.onPrimaryContainer,
                            style = type.bodyMedium)
                        IconButton(onClick = planner::dismiss) { Icon(Icons.Default.Close, stringResource(Res.string.dismiss)) }
                    }
                    NavDisplay(
                        backStack = current.routes, onBack = { planner.back() },
                        modifier = Modifier.fillMaxSize(),
                        entryProvider = { route ->
                            NavEntry(route) { key ->
                                when (key) {
                                    "explore", "catalog" -> Explore(key == "catalog")
                                    "detail" -> Details()
                                    "plan" -> PlanForm()
                                    "matches" -> Matches()
                                    "itinerary", "snapshot" -> ItineraryPage(key == "snapshot")
                                    "nearby" -> NearbyPage()
                                    "saved", "downloads" -> SavedTrips(key == "downloads")
                                    "login", "register" -> AuthPage(key == "register")
                                    "profile", "password", "delete" -> EditAccount(key)
                                    "account" -> Account()
                                    "settings" -> Settings()
                                    "about", "contact", "help" -> Information(key)
                                }
                            }
                        }
                    )
                }
            }
        }
    }
}

@Composable private fun BrandBar() {
    val app = vm
    Row(Modifier.fillMaxWidth().statusBarsPadding().heightIn(min = 58.dp).padding(horizontal = 14.dp),
        verticalAlignment = Alignment.CenterVertically) {
        if (state.routes.size > 1) {
            IconButton(onClick = app::back, enabled = !state.busy) {
                Icon(Icons.AutoMirrored.Filled.ArrowBack, stringResource(Res.string.back))
            }
        } else {
            Canvas(Modifier.padding(end = 9.dp).size(35.dp)) {
                val w = size.width
                drawCircle(Color(0xff174837))
                drawCircle(Color(0xffF1B87C), w * .082f, androidx.compose.ui.geometry.Offset(.67f*w,.31f*w))
                val ridge = androidx.compose.ui.graphics.Path().apply {
                    moveTo(.19f*w,.68f*w); lineTo(.41f*w,.28f*w); lineTo(.55f*w,.55f*w)
                    lineTo(.66f*w,.43f*w); lineTo(.81f*w,.68f*w); close()
                }
                drawPath(ridge, Color.White, style = androidx.compose.ui.graphics.drawscope.Stroke(w*.044f))
            }
        }
        Text("TripSathi", style = MaterialTheme.typography.headlineMedium, color = palette.primary)
        Spacer(Modifier.weight(1f))
        val user = state.user
        if (user != null) FilledTonalButton(onClick = { app.tab("account") }, contentPadding = PaddingValues(horizontal = 16.dp)) {
            Text(user.name.take(1).uppercase())
        } else TextButton(onClick = { app.loginPage(false) }, enabled = state.route !in listOf("login", "register")) {
            Text(stringResource(Res.string.sign_in))
        }
    }
}

@Composable private fun Tabs() {
    val app = vm
    val s = state
    val tabs = listOf(
        Triple("explore", Res.string.explore, Icons.Default.Home),
        Triple("plan", Res.string.plan, Icons.Default.DateRange),
        Triple("saved", Res.string.saved, Icons.Default.Favorite),
        Triple("account", Res.string.account, Icons.Default.Person)
    )
    val active = when (s.route) {
        "itinerary", "matches", "nearby", "plan" -> "plan"
        "downloads", "snapshot" -> "saved"
        "login", "register", "profile", "password", "settings", "about", "contact", "help" -> "account"
        else -> s.routes.first()
    }
    NavigationBar(containerColor = palette.surfaceContainer, tonalElevation = 0.dp) {
        tabs.forEach { (key, label, icon) ->
            NavigationBarItem(selected = active == key, enabled = !s.busy,
                colors = NavigationBarItemDefaults.colors(indicatorColor = palette.primaryContainer,
                    selectedTextColor = palette.primary, selectedIconColor = palette.onPrimaryContainer),
                icon = { Icon(icon, null) },
                label = { Text(stringResource(label), fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis) },
                onClick = { app.tab(key) })
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable internal fun Page(refresh: (() -> Unit)? = null, loading: Boolean = false, content: @Composable ColumnScope.() -> Unit) {
    val body: @Composable () -> Unit = {
        Box(Modifier.fillMaxSize(), contentAlignment = Alignment.TopCenter) {
            Column(Modifier.widthIn(max = 820.dp).fillMaxSize().verticalScroll(rememberScrollState())
                .padding(horizontal = 18.dp, vertical = 12.dp),
                verticalArrangement = Arrangement.spacedBy(16.dp)) {
                content()
                Spacer(Modifier.height(20.dp))
            }
        }
    }
    if (refresh == null) body() else PullToRefreshBox(isRefreshing = loading, onRefresh = refresh) { body() }
}

@Composable internal fun Heading(title: String, large: Boolean = false) {
    Text(title, style = if (large) MaterialTheme.typography.headlineLarge else MaterialTheme.typography.headlineMedium)
}
@Composable internal fun Caption(text: String, modifier: Modifier = Modifier) {
    Text(text, modifier, style = MaterialTheme.typography.bodyMedium, color = palette.onSurfaceVariant)
}
@Composable internal fun Label(text: String) {
    Text(text.uppercase(), fontSize = 11.sp, lineHeight = 15.sp, fontWeight = FontWeight.Bold, color = palette.primary, letterSpacing = 1.3.sp)
}
@Composable internal fun Panel(modifier: Modifier = Modifier, action: (() -> Unit)? = null, content: @Composable ColumnScope.() -> Unit) {
    Surface(modifier.fillMaxWidth().clip(rounded).then(if (action != null) Modifier.clickable(onClick = action) else Modifier),
        shape = rounded, color = palette.surfaceContainer, border = BorderStroke(1.dp, palette.outlineVariant)) {
        Column(Modifier.padding(17.dp), verticalArrangement = Arrangement.spacedBy(10.dp), content = content)
    }
}
@Composable internal fun Notice(text: String, warn: Boolean = false) {
    Surface(shape = RoundedCornerShape(14.dp), color = if (warn) palette.secondaryContainer else palette.primaryContainer) {
        Text(text, Modifier.fillMaxWidth().padding(14.dp), style = MaterialTheme.typography.bodyMedium)
    }
}
@Composable internal fun Action(title: String, enabled: Boolean = true, secondary: Boolean = false, click: () -> Unit) {
    val modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)
    val available = enabled && !state.busy
    if (secondary) OutlinedButton(onClick = click, modifier = modifier, enabled = available) { Text(title) }
    else Button(onClick = click, modifier = modifier, enabled = available) { Text(title) }
}
@Composable internal fun Link(text: String, onClick: () -> Unit) {
    TextButton(onClick = onClick, contentPadding = PaddingValues(horizontal = 5.dp), enabled = !state.busy) { Text(text) }
}
@Composable internal fun MenuLine(text: String, icon: ImageVector = Icons.Default.Info, action: () -> Unit) {
    Row(Modifier.fillMaxWidth().heightIn(min = 50.dp).clip(RoundedCornerShape(12.dp)).clickable(onClick = action),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        Icon(icon, null, tint = palette.primary)
        Text(text, Modifier.weight(1f), style = MaterialTheme.typography.labelLarge)
        Icon(Icons.AutoMirrored.Filled.ArrowForward, null, tint = palette.onSurfaceVariant, modifier = Modifier.size(18.dp))
    }
}
@Composable internal fun Source(url: String?, label: String = stringResource(Res.string.view_source)) {
    val platform = device
    if (url?.startsWith("https://") == true || url?.startsWith("http://") == true)
        Link(label + " ↗") { platform.openUrl(url) }
}
@Composable internal fun Loading() {
    repeat(3) { Box(Modifier.fillMaxWidth().height(120.dp).background(palette.surfaceVariant, rounded)) }
}
@Composable internal fun Photo(id: String?, modifier: Modifier, uploaded: Boolean = false) {
    val res = when (id) {
        "D01" -> Res.drawable.d01; "D02" -> Res.drawable.d02; "D03" -> Res.drawable.d03
        "D04" -> Res.drawable.d04; "D05" -> Res.drawable.d05; "D06" -> Res.drawable.d06
        "D07" -> Res.drawable.d07; "D08" -> Res.drawable.d08; "D09" -> Res.drawable.d09
        "D10" -> Res.drawable.d10; else -> Res.drawable.hero
    }
    val painter = painterResource(res)
    if (uploaded) AsyncImage(vm.origin + "/api/destinations/$id/cover", null, modifier,
        placeholder = painter, error = painter, contentScale = ContentScale.Crop)
    else Image(painter, null, modifier, contentScale = ContentScale.Crop)
}
