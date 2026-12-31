package com.tripsathi.app

import android.app.Application
import android.app.KeyguardManager
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.widget.Toast
import android.view.WindowManager
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.biometric.BiometricManager.Authenticators.*
import androidx.biometric.BiometricPrompt
import androidx.core.content.FileProvider
import androidx.credentials.*
import androidx.credentials.exceptions.GetCredentialCancellationException
import androidx.fragment.app.FragmentActivity
import androidx.lifecycle.lifecycleScope
import androidx.room.Room
import com.google.android.libraries.identity.googleid.*
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.map
import org.koin.android.ext.koin.androidContext
import org.koin.androidx.viewmodel.ext.android.viewModel
import org.koin.core.context.startKoin
import org.koin.core.module.dsl.viewModelOf
import org.koin.dsl.module
import java.io.File
import kotlin.coroutines.resume

class TripApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        startKoin {
            androidContext(this@TripApplication)
            modules(module {
                single<Vault> { AndroidVault(androidContext()) }
                single { database(Room.databaseBuilder<TripDatabase>(androidContext(), "travel.db")) }
                single { TripApi(BuildConfig.API_ORIGIN, get()) }
                single { Repository(get(), get<TripDatabase>().store(), get()) }
                viewModelOf(::Planner)
            })
        }
    }
}

class MainActivity : FragmentActivity(), Device {
    private val planner: Planner by viewModel()
    private val credentials by lazy { CredentialManager.create(this) }
    private val exports by lazy { File(cacheDir, "shared").apply { mkdirs() } }
    private var pendingFile: String? = null
    private var unlockRequest: CancellableContinuation<Boolean>? = null
    private val legacyUnlock = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        unlockRequest?.takeIf { it.isActive }?.resume(result.resultCode == RESULT_OK)
        unlockRequest = null
    }
    private val savePdf = registerForActivityResult(ActivityResultContracts.CreateDocument("application/pdf")) { uri ->
        val source = pendingFile?.let { File(exports, it) }
        pendingFile = null
        if (uri != null && source != null) lifecycleScope.launch {
            val saved = withContext(Dispatchers.IO) {
                runCatching {
                    checkNotNull(contentResolver.openOutputStream(uri)).use { out -> source.inputStream().use { it.copyTo(out) } }
                    source.delete()
                }.isSuccess
            }
            toast(if (saved) "PDF saved" else "Couldn’t save PDF")
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        pendingFile = savedInstanceState?.getString("export")
        enableEdgeToEdge()
        lifecycleScope.launch {
            planner.state.map { it.unlocked.isNotEmpty() }.distinctUntilChanged().collect { locked ->
                if (locked) window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
                else window.clearFlags(WindowManager.LayoutParams.FLAG_SECURE)
            }
        }
        lifecycleScope.launch(Dispatchers.IO) {
            exports.listFiles()?.filter { it.lastModified() < nowMillis() - DAY }?.forEach { it.delete() }
        }
        setContent { TripSathi(planner, this) }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        outState.putString("export", pendingFile)
        super.onSaveInstanceState(outState)
    }

    override fun onResume() {
        super.onResume()
        planner.expireDownloads()
    }

    override fun onStop() {
        if (!isChangingConfigurations) planner.lockDownloads()
        super.onStop()
    }

    override suspend fun google(challenge: Challenge): String? {
        val option = GetSignInWithGoogleOption.Builder(challenge.client_id).setNonce(challenge.nonce).build()
        val request = GetCredentialRequest.Builder().addCredentialOption(option).build()
        return try {
            val credential = credentials.getCredential(this, request).credential
            require(credential is CustomCredential && credential.type == GoogleIdTokenCredential.TYPE_GOOGLE_ID_TOKEN_CREDENTIAL)
            GoogleIdTokenCredential.createFrom(credential.data).idToken
        } catch (_: GetCredentialCancellationException) {
            null
        } catch (e: CancellationException) {
            throw e
        } catch (_: Exception) {
            throw Problem(0, "Couldn’t sign in with Google. Check your Google account and Play services, or use email.")
        }
    }

    override suspend fun clearGoogle() {
        withContext(Dispatchers.IO) { exports.listFiles()?.forEach { it.delete() } }
        credentials.clearCredentialState(ClearCredentialStateRequest())
    }

    @Suppress("DEPRECATION")
    override suspend fun confirmUnlock(): Boolean {
        val keyguard = getSystemService(KeyguardManager::class.java)
        if (!keyguard.isDeviceSecure)
            throw Problem(0, "Set a PIN, pattern or password on your phone to use offline trips.")
        // API 26–29 cannot combine strong biometrics and device credentials in a single prompt.
        if (Build.VERSION.SDK_INT < 30) {
            val intent = keyguard.createConfirmDeviceCredentialIntent("Unlock TripSathi", "Access offline trips")
                ?: return false
            return suspendCancellableCoroutine { pending ->
                unlockRequest = pending
                legacyUnlock.launch(intent)
            }
        }
        return suspendCancellableCoroutine { pending ->
            val prompt = BiometricPrompt(this, object : BiometricPrompt.AuthenticationCallback() {
                override fun onAuthenticationSucceeded(result: BiometricPrompt.AuthenticationResult) {
                    if (pending.isActive) pending.resume(true)
                }
                override fun onAuthenticationError(code: Int, message: CharSequence) {
                    if (pending.isActive) pending.resume(false)
                }
            })
            pending.invokeOnCancellation { prompt.cancelAuthentication() }
            val options = BiometricPrompt.PromptInfo.Builder().setTitle("Unlock TripSathi")
                .setSubtitle("Confirm your identity to access offline trips")
                .setAllowedAuthenticators(BIOMETRIC_STRONG or DEVICE_CREDENTIAL)
                .build()
            prompt.authenticate(options)
        }
    }

    private fun toast(text: String) = Toast.makeText(this, text, Toast.LENGTH_SHORT).show()
    override fun openUrl(url: String) {
        val uri = Uri.parse(url)
        if (uri.scheme !in listOf("http", "https") || uri.host.isNullOrEmpty() || uri.userInfo != null) return
        runCatching { startActivity(Intent(Intent.ACTION_VIEW, uri)) }.onFailure { toast("No browser available") }
    }
    override fun contact(topic: String, message: String) {
        val uri = Uri.parse("mailto:$CONTACT?subject=" + Uri.encode("TripSathi · $topic") + "&body=" + Uri.encode(message))
        runCatching { startActivity(Intent(Intent.ACTION_SENDTO, uri)) }.onFailure { toast("Open webmail and copy your message instead.") }
    }
    override fun copy(text: String) {
        getSystemService(ClipboardManager::class.java).setPrimaryClip(ClipData.newPlainText("TripSathi", text))
        if (Build.VERSION.SDK_INT < 33) toast("Copied")
    }
    override fun export(trip: Itinerary, share: Boolean) {
        lifecycleScope.launch {
            runCatching {
                val name = "TripSathi-${trip.destination_id}-${nowMillis()}.pdf"
                val file = File(exports, name)
                withContext(Dispatchers.IO) { writePdf(file, trip) }
                if (share) {
                    val uri = FileProvider.getUriForFile(this@MainActivity, "$packageName.share", file)
                    val intent = Intent(Intent.ACTION_SEND).setType("application/pdf").putExtra(Intent.EXTRA_STREAM, uri)
                        .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                    startActivity(Intent.createChooser(intent, "Share itinerary"))
                } else {
                    pendingFile = name
                    savePdf.launch(name)
                }
            }.onFailure { toast("Couldn’t export the itinerary") }
        }
    }
}
