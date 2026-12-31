package com.tripsathi.app

import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.input.*
import androidx.compose.ui.unit.dp
import com.tripsathi.resources.*
import org.jetbrains.compose.resources.*

const val CONTACT = "ga6395816@gmail.com"

@Composable private fun Input(title: String, value: String, email: Boolean = false, update: (String) -> Unit) {
    OutlinedTextField(value, update, Modifier.fillMaxWidth(), label = { Text(title) }, singleLine = true,
        keyboardOptions = KeyboardOptions(keyboardType = if (email) KeyboardType.Email else KeyboardType.Text))
}

@Composable private fun Secret(title: String, value: String, update: (String) -> Unit) {
    var visible by remember { mutableStateOf(false) }
    OutlinedTextField(value, { if (it.length <= 128) update(it) }, Modifier.fillMaxWidth(), label = { Text(title) },
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
        singleLine = true, visualTransformation = if (visible) VisualTransformation.None else PasswordVisualTransformation(),
        trailingIcon = { TextButton(onClick = { visible = !visible }) { Text(if (visible) stringResource(Res.string.hide) else stringResource(Res.string.show)) } })
}

@Composable private fun PasswordHint(password: String, repeat: String) {
    Caption(stringResource(Res.string.password_rules))
    if (repeat.isNotEmpty() && password != repeat) Text(stringResource(Res.string.password_mismatch), color = palette.error)
}

@Composable private fun Google(title: String, link: Boolean = false) {
    val app = vm
    val platform = device
    OutlinedButton(onClick = { app.google(platform, link) }, enabled = !state.busy,
        modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
        colors = ButtonDefaults.outlinedButtonColors(containerColor = Color.White, contentColor = Color(0xff313D37))) {
        Image(painterResource(Res.drawable.google_g), null, Modifier.size(20.dp))
        Spacer(Modifier.width(12.dp))
        Text(title)
    }
}

@Composable internal fun AuthPage(register: Boolean) {
    val app = vm
    val s = state
    var name by rememberSaveable { mutableStateOf("") }
    var email by rememberSaveable { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var repeat by remember { mutableStateOf("") }
    val title = stringResource(if (register) Res.string.create_account else Res.string.sign_in)
    Page {
        Photo("D09", Modifier.fillMaxWidth().height(105.dp).clip(rounded))
        Heading(if (register) title else stringResource(Res.string.welcome_back), true)
        if (s.saveAfterLogin) Notice(stringResource(Res.string.save_after_login))
        if (s.session.google_enabled) {
            Google(stringResource(if (register) Res.string.sign_up_google else Res.string.sign_in_google))
            Label(stringResource(Res.string.or_use_email))
        } else if (!s.busy) Caption(stringResource(Res.string.google_unavailable))
        if (register) Input(stringResource(Res.string.name), name) { name = it.take(80) }
        Input(stringResource(Res.string.email), email, email = true) { email = it }
        Secret(stringResource(Res.string.password), password) { password = it }
        if (register) {
            Secret(stringResource(Res.string.repeat_password), repeat) { repeat = it }
            PasswordHint(password, repeat)
        }
        Action(title, '@' in email && password.isNotEmpty() && (!register || (name.isNotBlank() && password == repeat && password.length >= 8))) {
            app.login(email, password, name.takeIf { register })
        }
        Action(stringResource(if (register) Res.string.sign_in else Res.string.create_account), secondary = true) {
            app.loginPage(!register)
        }
    }
}

@Composable internal fun Account() {
    val app = vm
    val platform = device
    val s = state
    val user = s.user
    var logout by remember { mutableStateOf(false) }
    Page(app::refreshAccount, s.refreshing) {
        Heading(stringResource(Res.string.account), true)
        if (user == null && s.refreshing) {
            Loading()
        } else if (user == null) {
            Photo("D03", Modifier.fillMaxWidth().height(148.dp).clip(rounded))
            Caption(stringResource(Res.string.guest_help))
            Action(stringResource(Res.string.sign_in)) { app.loginPage(false) }
            Action(stringResource(Res.string.create_account), secondary = true) { app.loginPage(true) }
        } else {
            Panel {
                Heading(user.name)
                Caption(user.email)
                if (user.google) Caption(stringResource(Res.string.google_account_connected))
                else if (s.session.google_enabled) Google(stringResource(Res.string.connect_google), true)
                MenuLine(stringResource(Res.string.edit_profile), Icons.Default.Edit) { app.go("profile") }
                MenuLine(if (user.has_password) stringResource(Res.string.change_password) else stringResource(Res.string.set_password), Icons.Default.Lock) { app.go("password") }
                MenuLine(stringResource(Res.string.delete_account), Icons.Default.Delete) { app.go("delete") }
            }
        }
        Panel {
            MenuLine(stringResource(Res.string.saved_trips), Icons.Default.Favorite) { app.tab("saved") }
            MenuLine(stringResource(Res.string.settings), Icons.Default.Settings) { app.go("settings") }
            MenuLine(stringResource(Res.string.how_it_works)) { app.go("help") }
            MenuLine(stringResource(Res.string.about)) { app.go("about") }
            MenuLine(stringResource(Res.string.contact), Icons.Default.Email) { app.go("contact") }
        }
        if (user != null || s.downloaded.isNotEmpty() || s.localSession) Action(stringResource(Res.string.sign_out), secondary = true) { logout = true }
    }
    if (logout) Confirm(stringResource(Res.string.sign_out_description), stringResource(Res.string.logout_warning),
        stringResource(Res.string.sign_out), { logout = false }) { app.logout(platform) }
}

@Composable internal fun EditAccount(action: String) {
    val app = vm
    val platform = device
    val user = state.user ?: return
    var name by rememberSaveable { mutableStateOf(user.name) }
    var email by rememberSaveable { mutableStateOf(user.email) }
    var current by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var repeat by remember { mutableStateOf("") }
    var confirm by remember { mutableStateOf(false) }
    val sensitive = action != "profile" || email.trim() != user.email
    val execute = { app.modify(platform, action, name, email, password, current) }
    Page {
        when (action) {
            "profile" -> {
                Heading(stringResource(Res.string.edit_profile), true)
                Input(stringResource(Res.string.name), name) { name = it.take(80) }
                Input(stringResource(Res.string.email), email, true) { email = it }
            }
            "password" -> {
                Heading(stringResource(Res.string.new_password), true)
                Secret(stringResource(Res.string.new_password), password) { password = it }
                Secret(stringResource(Res.string.confirm_new_password), repeat) { repeat = it }
                PasswordHint(password, repeat)
            }
            "delete" -> {
                Heading(stringResource(Res.string.delete_account), true)
                Notice(stringResource(Res.string.delete_warning), true)
            }
        }
        if (sensitive && user.has_password) Secret(stringResource(Res.string.current_password), current) { current = it }
        else if (sensitive) Caption(stringResource(Res.string.google_confirm))
        val valid = name.isNotBlank() && '@' in email && (!sensitive || !user.has_password || current.isNotEmpty()) &&
            (action != "password" || password == repeat && password.length >= 8)
        Action(if (action == "delete") stringResource(Res.string.delete_account) else stringResource(Res.string.save_changes), valid) {
            if (action == "delete") confirm = true else execute()
        }
    }
    if (confirm) Confirm(stringResource(Res.string.delete_my_account), stringResource(Res.string.this_cannot_be_undone), stringResource(Res.string.delete_permanently), { confirm = false }, execute)
}

@Composable internal fun Settings() {
    val app = vm
    val s = state
    Page {
        Heading(stringResource(Res.string.settings), true)
        Panel {
            Label(stringResource(Res.string.appearance))
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("System" to Res.string.system, "Light" to Res.string.light, "Dark" to Res.string.dark).forEach { (option, label) ->
                    FilterChip(s.appearance == option, { app.appearance(option) }, label = { Text(stringResource(label)) })
                }
            }
        }
        Panel {
            Label(stringResource(Res.string.offline_storage))
            Text("${s.downloaded.size} downloaded trips")
            Caption(stringResource(Res.string.download_requirements))
            if (s.downloaded.isNotEmpty()) {
                val platform = device
                Link(stringResource(Res.string.manage_downloads)) { app.unlock(platform) }
            }
        }
        Caption(stringResource(Res.string.region_defaults))
        Caption(stringResource(Res.string.tripsathi_1_0_beta))
    }
}

@Composable internal fun Information(route: String) {
    val platform = device
    val app = vm
    Page {
        when (route) {
            "about" -> {
                Photo("D03", Modifier.fillMaxWidth().height(196.dp).clip(rounded))
                Heading(stringResource(Res.string.about), true)
                Text(stringResource(Res.string.about_summary))
                Caption(stringResource(Res.string.about_prices))
                Action(stringResource(Res.string.plan_a_trip)) { app.tab("plan") }
                Source(PRODUCTION + "/credits.html", stringResource(Res.string.photo_credits))
                Source(PRODUCTION + "/licenses.txt", stringResource(Res.string.fonts_and_icon_licenses))
                Source(PRODUCTION + "/status", stringResource(Res.string.system_status))
            }
            "help" -> {
                Heading(stringResource(Res.string.how_it_works), true)
                Panel {
                    Text(stringResource(Res.string.step_1_explore_or_plan))
                    Caption(stringResource(Res.string.help_explore))
                    Text(stringResource(Res.string.step_2_compare))
                    Caption(stringResource(Res.string.help_methods))
                    Text(stringResource(Res.string.step_3_check_costs))
                    Caption(stringResource(Res.string.help_estimates))
                    Text(stringResource(Res.string.step_4_keep_your_plan))
                    Caption(stringResource(Res.string.help_saved))
                }
            }
            "contact" -> {
                var message by rememberSaveable { mutableStateOf("") }
                val defaultTopic = stringResource(Res.string.general_question)
                var topic by rememberSaveable { mutableStateOf(defaultTopic) }
                var name by rememberSaveable { mutableStateOf("") }
                Heading(stringResource(Res.string.contact), true)
                Text(CONTACT)
                Link(stringResource(Res.string.copy_email_address)) { platform.copy(CONTACT) }
                Input(stringResource(Res.string.your_name_optional), name) { name = it.take(80) }
                Input(stringResource(Res.string.topic), topic) { topic = it.take(80) }
                OutlinedTextField(message, { message = it.take(1000) }, Modifier.fillMaxWidth(), minLines = 4,
                    label = { Text(stringResource(Res.string.message)) }, supportingText = { Text("${message.length} / 1000") })
                val body = listOf(message.trim(), name.trim()).filter { it.isNotBlank() }.joinToString("\n\n")
                Caption(stringResource(Res.string.email_draft_help))
                Action(stringResource(Res.string.open_email_app), message.isNotBlank()) { platform.contact(topic, body) }
                Link(stringResource(Res.string.copy_message)) { platform.copy(body) }
            }
        }
    }
}
