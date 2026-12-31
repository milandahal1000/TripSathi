package com.tripsathi.app

import android.app.KeyguardManager
import android.content.Context
import android.os.Build
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties.*
import android.util.Base64
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

private const val SESSION = "tripsathi.session"
private const val TRIPS = "tripsathi.downloads"

class AndroidVault(private val context: Context) : Vault {
    private val settings = context.getSharedPreferences("local", Context.MODE_PRIVATE)
    private val keystore by lazy { KeyStore.getInstance("AndroidKeyStore").apply { load(null) } }

    override var appearance: String
        get() = settings.getString("appearance", "System") ?: "System"
        set(value) { settings.edit().putString("appearance", value).apply() }

    @Suppress("DEPRECATION")
    private fun key(alias: String): SecretKey {
        if (alias == TRIPS && !context.getSystemService(KeyguardManager::class.java).isDeviceSecure)
            throw Problem(0, "Set a screen lock before using offline trips.")
        (keystore.getKey(alias, null) as? SecretKey)?.let { return it }
        val spec = KeyGenParameterSpec.Builder(alias, PURPOSE_ENCRYPT or PURPOSE_DECRYPT)
            .setBlockModes(BLOCK_MODE_GCM).setEncryptionPaddings(ENCRYPTION_PADDING_NONE)
        if (alias == TRIPS) {
            spec.setUserAuthenticationRequired(true)
            if (Build.VERSION.SDK_INT >= 30)
                spec.setUserAuthenticationParameters(60, AUTH_DEVICE_CREDENTIAL or AUTH_BIOMETRIC_STRONG)
            else spec.setUserAuthenticationValidityDurationSeconds(60)
        }
        return KeyGenerator.getInstance(KEY_ALGORITHM_AES, "AndroidKeyStore").run {
            init(spec.build())
            generateKey()
        }
    }

    private fun seal(alias: String, bytes: ByteArray): ByteArray {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, key(alias))
        return cipher.iv + cipher.doFinal(bytes)
    }

    private fun open(alias: String, data: ByteArray): ByteArray {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, key(alias), GCMParameterSpec(128, data, 0, 12))
        return cipher.doFinal(data, 12, data.size - 12)
    }

    private var inMemory: String? = null
    override fun readSession(): String? {
        if (settings.getLong("expiry", 0L) <= nowMillis()) return null
        inMemory?.let { return it }
        val encoded = settings.getString(SESSION, null) ?: return null
        return runCatching { open(SESSION, Base64.decode(encoded, Base64.NO_WRAP)).decodeToString() }
            .onFailure { writeSession(null) }.getOrNull()?.also { inMemory = it }
    }

    override fun writeSession(token: String?) {
        if (token == null) {
            inMemory = null
            settings.edit().remove(SESSION).remove("expiry").apply()
        } else {
            val encoded = Base64.encodeToString(seal(SESSION, token.encodeToByteArray()), Base64.NO_WRAP)
            settings.edit().putString(SESSION, encoded).putLong("expiry", nowMillis() + 7 * DAY).apply()
            inMemory = token
        }
    }

    override fun encrypt(snapshot: ByteArray) = seal(TRIPS, snapshot)
    override fun decrypt(data: ByteArray) = try {
        open(TRIPS, data)
    } catch (_: Exception) {
        throw Problem(0, "Unlock failed. If the screen lock changed, download a fresh copy.")
    }

    override fun clearDownloads() {
        if (keystore.containsAlias(TRIPS)) keystore.deleteEntry(TRIPS)
    }
}
