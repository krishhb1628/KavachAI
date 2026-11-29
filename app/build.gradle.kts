plugins {
    alias(libs.plugins.android.application)
}

android {
    namespace = "com.kavach.payguard"
    compileSdk = 37

    defaultConfig {
        applicationId = "com.kavach.payguard"
        minSdk = 24
        targetSdk = 37
        versionCode = 1
        versionName = "1.0"
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

/**
 * index.html in the project root is the single source of truth for the UI.
 * It is copied into the APK assets before the asset merge, so the WebView
 * always ships the current prototype without a manual copy step.
 */
val copyWebPrototype = tasks.register<Copy>("copyWebPrototype") {
    from(rootProject.file("index.html"))
    into(layout.projectDirectory.dir("src/main/assets"))
}

tasks.matching { it.name.startsWith("merge") && it.name.endsWith("Assets") }.configureEach {
    dependsOn(copyWebPrototype)
}
