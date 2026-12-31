package com.tripsathi.app

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*
import kotlinx.serialization.json.*

data class ScreenState(
    val routes: List<String> = listOf("explore"),
    val places: List<Destination> = emptyList(), val detail: Destination? = null,
    val loading: Boolean = true, val stale: Boolean = false, val cachedAt: Long = 0L,
    val session: Session = Session(), val localSession: Boolean = false, val busy: Boolean = false, val refreshing: Boolean = false,
    val error: String? = null, val message: String? = null,
    val draft: Trip = Trip(), val suggestions: Suggestions? = null, val matchesFor: Trip? = null,
    val active: Itinerary? = null, val previous: Itinerary? = null,
    val saved: List<Saved> = emptyList(), val snapshot: Itinerary? = null,
    val downloaded: Set<String> = emptySet(), val unlocked: List<OfflineTrip> = emptyList(),
    val offlineView: Boolean = false, val saveAfterLogin: Boolean = false,
    val appearance: String = "System",
) {
    val route get() = routes.last()
    val user get() = session.user
}

class Planner(private val repo: Repository) : ViewModel() {
    private val api = repo.api
    val origin = api.origin
    private val mutable = MutableStateFlow(ScreenState(appearance = repo.vault.appearance, localSession = repo.vault.readSession() != null))
    val state = mutable.asStateFlow()
    private val s get() = mutable.value
    private fun change(transform: ScreenState.() -> ScreenState) { mutable.update { it.transform() } }
    private var catalogJob: Job? = null
    private var detailsJob: Job? = null
    private var accountJob: Job? = null

    init {
        loadPlaces()
        expireDownloads()
        refreshAccount()
    }

    private suspend fun restore() {
        val result = api.session()
        if (result.user == null) api.forgetSession()
        val versions = repo.reconcile(result.account_id)
        if (result.account_id != s.session.account_id) {
            lockDownloads()
            change { copy(saved = emptyList(), snapshot = null) }
        }
        change { copy(session = result, localSession = result.user != null, downloaded = versions) }
        if (result.user != null) loadSaved()
    }

    private suspend fun loadSaved() {
        val rows = api.saved()
        val keys = repo.reconcile(s.session.account_id, rows.map { it.version }.toSet())
        change { copy(saved = rows, downloaded = keys, unlocked = unlocked.filter { it.itinerary.version in keys }) }
    }

    private fun runAction(action: suspend () -> Unit) {
        if (s.busy) return
        accountJob?.cancel()
        change { copy(busy = true, refreshing = false, error = null, message = null) }
        viewModelScope.launch {
            try {
                action()
            } catch (e: CancellationException) {
                throw e
            } catch (e: Problem) {
                if (e.code == 401 && s.user != null && s.route !in listOf("password", "profile", "delete", "account")) {
                    change { copy(session = session.copy(user = null, account_id = null), saved = emptyList(), snapshot = null) }
                }
                change { copy(error = e.message) }
            } catch (_: Exception) {
                change { copy(error = "Couldn’t finish this action. Please try again.") }
            } finally {
                change { copy(busy = false) }
            }
        }
    }
    fun loadPlaces(refresh: Boolean = false) {
        catalogJob?.cancel()
        change { copy(loading = true) }
        catalogJob = viewModelScope.launch {
            try {
                repo.catalog("destinations", refresh) { row ->
                    val result = json.decodeFromString<List<Destination>>(row.value)
                    change { copy(places = result, cachedAt = row.updated, stale = false) }
                }
            } catch (e: CancellationException) { throw e }
            catch (_: Exception) { change { copy(stale = true) } }
            finally { if (isActive) change { copy(loading = false) } }
        }
    }
    fun detail(id: String) {
        detailsJob?.cancel()
        if (s.route != "detail") go("detail")
        change { copy(detail = places.find { it.id == id }, error = null) }
        detailsJob = viewModelScope.launch {
            try {
                repo.catalog("destinations/$id", false) { row ->
                    val result = json.decodeFromString<Destination>(row.value)
                    change { copy(detail = result) }
                }
            } catch (e: CancellationException) { throw e }
            catch (e: Exception) {
                if (s.route == "detail") change {
                    if ((e as? Problem)?.code == 404) copy(detail = null, error = "Destination no longer available.")
                    else copy(error = "Offline. Only previously loaded details are available.")
                }
            }
        }
    }

    fun dismiss() = change { copy(error = null, message = null) }
    fun appearance(value: String) {
        repo.vault.appearance = value
        change { copy(appearance = value) }
    }
    fun go(route: String) {
        val index = s.routes.indexOf(route)
        change {
            copy(routes = if (index < 0) routes + route else routes.take(index + 1), error = null, message = null)
        }
    }
    fun tab(route: String) {
        change { copy(routes = listOf(route), saveAfterLogin = false, message = null, error = null, snapshot = null, offlineView = false, unlocked = emptyList()) }
        if (route == "saved" || route == "account") refreshAccount()
    }
    fun back() {
        if (s.routes.size == 1) { tab("explore"); return }
        change {
            copy(routes = routes.dropLast(1), saveAfterLogin = saveAfterLogin && route !in listOf("login", "register"),
                error = null, message = null, snapshot = if (route == "snapshot") null else snapshot)
        }
    }
    fun editDraft(draft: Trip) = change { copy(draft = draft, error = null) }
    fun choose(id: String?) {
        editDraft(s.draft.copy(destination_id = id))
        go("plan")
    }
    fun startOver() {
        change { copy(draft = Trip(), suggestions = null, matchesFor = null, active = null, previous = null) }
        tab("plan")
    }
    fun submit() {
        val draft = s.draft
        if (draft.destination_id != null) {
            build(draft.request(draft.destination_id, s.active?.request()))
        } else runAction {
            val result = api.rank(draft)
            change { copy(suggestions = result, matchesFor = draft) }
            go("matches")
        }
    }
    fun build(request: Request) = runAction {
        val result = api.plan(request)
        change {
            copy(active = result, previous = active?.takeIf { it.plan.days.isNotEmpty() },
                draft = request.draft().copy(preferences = draft.preferences))
        }
        go("itinerary")
    }
    fun undo() {
        val old = s.previous ?: return
        change { copy(active = old, previous = null, draft = old.request().draft().copy(preferences = draft.preferences)) }
        go("itinerary")
    }
    fun loginPage(register: Boolean) {
        val next = if (register) "register" else "login"
        if (s.route in setOf("login", "register")) change { copy(routes = routes.dropLast(1) + next, error = null) }
        else go(next)
    }
    // Cached destinations and phone unlock must stay usable while Railway is waking up.
    fun refreshAccount() {
        if (s.busy || accountJob?.isActive == true) return
        change { copy(refreshing = true, error = null) }
        accountJob = viewModelScope.launch {
            try {
                restore()
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                if (s.route == "saved" || s.route == "account") change {
                    copy(error = (e as? Problem)?.message ?: "Couldn’t refresh your account. Swipe down to retry.")
                }
            } finally {
                if (isActive) change { copy(refreshing = false) }
            }
        }
    }

    private suspend fun signedIn() {
        val pending = s.saveAfterLogin
        val login = s.route in listOf("login", "register")
        if (login) back()
        restore()
        if (pending && s.user != null) saveActive()
    }
    fun login(email: String, password: String, name: String?) = runAction {
        api.call(if (name == null) "auth/login" else "auth/register", buildJsonObject {
            put("email", email.trim()); put("password", password)
            if (name != null) put("name", name.trim())
        })
        signedIn()
    }
    fun google(device: Device, link: Boolean = false) = runAction {
        val credential = device.google(api.google()) ?: return@runAction
        api.call("auth/google", buildJsonObject { put("credential", credential); put("link", link) })
        signedIn()
    }
    fun modify(device: Device, action: String, name: String, email: String, password: String, current: String) = runAction {
        val sensitive = action != "profile" || email.trim() != s.user?.email
        val credential = if (sensitive && s.user?.has_password == false)
            device.google(api.google()) ?: return@runAction else null
        api.call("auth/$action", buildJsonObject {
            when (action) {
                "profile" -> { put("name", name.trim()); put("email", email.trim()) }
                "password" -> put("new_password", password)
                "delete" -> put("confirm", "delete")
            }
            if (credential != null) put("credential", credential)
            else if (sensitive) put("current_password", current)
        })
        if (action == "delete") clear(device)
        else { back(); restore(); change { copy(message = "Account updated") } }
    }
    fun logout(device: Device) = runAction {
        val failed = runCatching { withTimeout(5_000) { api.call("auth/logout", buildJsonObject {}) } }.isFailure
        clear(device)
        if (failed) change { copy(message = "Signed out on this phone. The server couldn’t be reached.") }
    }
    private suspend fun clear(device: Device) {
        api.forgetSession()
        repo.clearPrivate()
        change {
            ScreenState(places = places, appearance = appearance, stale = stale, cachedAt = cachedAt, loading = false,
                session = Session(google_enabled = session.google_enabled), message = "Signed out")
        }
        runCatching { device.clearGoogle() }
    }

    fun save() {
        if (s.user == null) {
            change { copy(saveAfterLogin = true) }
            loginPage(false)
        } else runAction { saveActive() }
    }
    private suspend fun saveActive() {
        api.save(s.active ?: return)
        loadSaved()
        change { copy(message = "Saved to your trips") }
    }
    fun openSaved(version: String) = runAction {
        val trip = api.trip(version)
        change { copy(snapshot = trip, offlineView = false) }
        go("snapshot")
    }
    fun remove(version: String) = runAction {
        api.call("auth/trips/$version", delete = true)
        forget(version)
        loadSaved()
    }
    private suspend fun forget(version: String) {
        repo.forget(version)
        change { copy(downloaded = downloaded - version, unlocked = unlocked.filterNot { it.itinerary.version == version }) }
    }
    fun removeDownload(version: String) = runAction { forget(version) }

    fun download(device: Device, version: String) = runAction {
        val owner = s.session.account_id ?: throw Problem(401, "Sign in again before downloading.")
        val trip = api.trip(version)
        if (!device.confirmUnlock()) return@runAction
        repo.download(owner, trip)
        change { copy(downloaded = downloaded + version, unlocked = emptyList(), message = "Downloaded for 30 days") }
    }
    fun unlock(device: Device) = runAction {
        if (!device.confirmUnlock()) return@runAction
        val rows = repo.unlock(s.session.account_id)
        change { copy(unlocked = rows, downloaded = rows.map { it.itinerary.version }.toSet()) }
        go("downloads")
    }
    fun openOffline(trip: OfflineTrip) {
        if (trip.expires <= nowMillis()) { lockDownloads(); return }
        change { copy(snapshot = trip.itinerary, offlineView = true) }
        go("snapshot")
    }
    fun lockDownloads() {
        change {
            val locked = routes.takeWhile { it != "downloads" }
            copy(unlocked = emptyList(), offlineView = false, routes = locked.ifEmpty { listOf("saved") },
                snapshot = if (offlineView) null else snapshot)
        }
    }
    fun expireDownloads() {
        if (s.unlocked.any { it.expires <= nowMillis() }) lockDownloads()
        viewModelScope.launch {
            val versions = repo.reconcile(s.session.account_id)
            change { copy(downloaded = versions) }
        }
    }
}
