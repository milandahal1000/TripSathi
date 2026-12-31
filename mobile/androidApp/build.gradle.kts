plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.plugin.compose")
}

val testingKeys = file(System.getenv("TRIPSATHI_KEYS") ?: "${System.getProperty("user.home")}/.local/share/tripsathi-mobile")
val live = "https://tripsathi-production.up.railway.app"
android {
    namespace = "com.tripsathi.app"
    compileSdk { version = release(37) { minorApiLevel = 1 } }
    defaultConfig {
        applicationId = "com.tripsathi.app"
        minSdk = 26
        targetSdk = 37
        versionCode = 1
        versionName = "1.0.0-beta01"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        buildConfigField("String", "API_ORIGIN", "\"$live\"")
    }
    buildFeatures { compose = true; buildConfig = true }
    signingConfigs {
        if (testingKeys.resolve("testing.p12").exists()) create("qa") {
            storeFile = testingKeys.resolve("testing.p12")
            keyAlias = "tripsathi"
            storePassword = testingKeys.resolve("signing.pass").readText().trim()
            keyPassword = storePassword
        }
    }
    buildTypes {
        debug {
            val local = providers.gradleProperty("localApi").orNull
            if (local != null) {
                require(local == "http://10.0.2.2:8000" || local == "http://127.0.0.1:8000")
                applicationIdSuffix = ".dev"
                buildConfigField("String", "API_ORIGIN", "\"$local\"")
            }
        }
        create("qa") {
            initWith(getByName("release"))
            signingConfig = signingConfigs.findByName("qa")
            matchingFallbacks += "release"
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    packaging { resources.excludes += setOf("META-INF/AL2.0", "META-INF/LGPL2.1") }
}
dependencies {
    implementation(project(":shared"))
    implementation("androidx.activity:activity-compose:1.13.1")
    implementation("androidx.lifecycle:lifecycle-viewmodel-ktx:2.10.0")
    implementation("androidx.compose.ui:ui:1.13.0")
    implementation("androidx.credentials:credentials:1.6.0")
    implementation("androidx.credentials:credentials-play-services-auth:1.6.0")
    implementation("com.google.android.libraries.identity.googleid:googleid:1.2.1")
    implementation("androidx.biometric:biometric:1.4.0")
    implementation("io.insert-koin:koin-android:4.2.2")
    androidTestImplementation("androidx.test.ext:junit:1.3.0")
    androidTestImplementation("androidx.compose.ui:ui-test-junit4:1.13.0")
}
