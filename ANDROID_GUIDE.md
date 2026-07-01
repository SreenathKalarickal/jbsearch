# Android Conversion Guide — jb-search

This guide explains how to convert the jb-search web application into a native Android app. Two strategies are covered:

1. **Strategy A — React Native port** (recommended): Reuse the existing React component logic by migrating the Vite + React web frontend to React Native.
2. **Strategy B — WebView wrapper** (quickest path): Ship the existing React web app inside a native Android WebView shell, communicating with a remote or on-device FastAPI server.

Both strategies keep the **Python FastAPI backend unchanged** — only the frontend delivery mechanism changes.

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Prerequisites](#2-prerequisites)
3. [Strategy A — React Native Port](#3-strategy-a--react-native-port)
   - 3.1 [Project Scaffolding](#31-project-scaffolding)
   - 3.2 [Migrating the API Client](#32-migrating-the-api-client)
   - 3.3 [Migrating Each Screen](#33-migrating-each-screen)
   - 3.4 [Navigation](#34-navigation)
   - 3.5 [File Picker (Resume Upload)](#35-file-picker-resume-upload)
   - 3.6 [Backend Connectivity](#36-backend-connectivity)
   - 3.7 [Build and Sign the APK](#37-build-and-sign-the-apk)
4. [Strategy B — WebView Wrapper](#4-strategy-b--webview-wrapper)
   - 4.1 [Create the Android Project](#41-create-the-android-project)
   - 4.2 [Add WebView Activity](#42-add-webview-activity)
   - 4.3 [Run the Backend](#43-run-the-backend)
   - 4.4 [Build the APK](#44-build-the-apk)
5. [Backend Deployment Options](#5-backend-deployment-options)
   - 5.1 [Remote Server (Recommended)](#51-remote-server-recommended)
   - 5.2 [On-Device with Termux](#52-on-device-with-termux)
6. [Android Permissions](#6-android-permissions)
7. [Feature Mapping: Web → Android](#7-feature-mapping-web--android)
8. [Known Limitations](#8-known-limitations)

---

## 1. Architecture Overview

```
Current (Web)                      Android Target
─────────────────────              ──────────────────────────────────
Browser (localhost:5173)           Android App (APK)
    React + Tailwind CSS     →         React Native  [Strategy A]
                                   OR  WebView shell [Strategy B]
         │                                   │
         ▼                                   ▼
FastAPI  (localhost:8000)          FastAPI  (remote VPS / cloud)
    Ollama (local LLM)                 Ollama (server-side)
    SQLite                             SQLite / PostgreSQL
    Playwright (browser auto)          Playwright (server-side only)
```

The FastAPI backend **cannot run on a standard Android device** in production because:
- Ollama requires significant RAM (≥8 GB) for LLM inference.
- Playwright drives a full Chromium browser (desktop-class resource use).
- Python packages depend on native shared libraries not available in the Android runtime.

The backend must be deployed to a server (VPS, cloud VM, or a PC on your LAN). The Android app is purely the UI layer.

---

## 2. Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Node.js | 18+ | React Native CLI / Metro bundler |
| JDK | 17+ | Android build toolchain |
| Android Studio | Hedgehog+ | SDK manager, emulator, signing |
| Android SDK | API 26+ (Android 8) | Minimum target |
| React Native CLI | latest | `npx react-native` |
| A FastAPI server | running remotely | Backend API |

Install Android Studio and set `ANDROID_HOME`:

```bash
export ANDROID_HOME=$HOME/Library/Android/sdk          # macOS
export ANDROID_HOME=$HOME/Android/Sdk                  # Linux
export PATH=$PATH:$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools
```

---

## 3. Strategy A — React Native Port

### 3.1 Project Scaffolding

```bash
# Create a new React Native TypeScript project
npx react-native@latest init JbSearch --template react-native-template-typescript
cd JbSearch

# Install equivalents of the current web dependencies
npm install @react-navigation/native @react-navigation/bottom-tabs
npm install react-native-screens react-native-safe-area-context
npm install axios
npm install react-native-document-picker    # replaces <input type="file">
npm install react-native-vector-icons       # replaces lucide-react
npm install @react-native-async-storage/async-storage
npx pod-install ios  # iOS only; skip for Android-only builds
```

### 3.2 Migrating the API Client

The existing [frontend/src/api/client.ts](frontend/src/api/client.ts) uses Axios and plain TypeScript interfaces — it works in React Native without changes except for the base URL.

Create `src/api/client.ts` in the React Native project:

```typescript
import axios from "axios";

// Replace with your server's IP / domain
const BASE_URL = "http://YOUR_SERVER_IP:8000";

const api = axios.create({ baseURL: BASE_URL });

export interface ResumeProfile {
  name: string;
  email: string;
  skills: string[];
  target_roles: string[];
  experience_years: number;
}

export interface JobListing {
  title: string;
  company: string;
  location: string;
  url: string;
  portal: "naukri" | "linkedin" | "workday";
  match_score: number;
  description: string;
}

export interface AppliedJob {
  company: string;
  role: string;
  portal: string;
  applied_date: string;
  job_url: string;
  status: string;
}

export interface WorkdayStatusEvent {
  step: string;
  message: string;
}

// Upload resume — uses FormData with a file from react-native-document-picker
export async function analyseResume(fileUri: string, fileName: string, mimeType: string) {
  const form = new FormData();
  form.append("file", { uri: fileUri, name: fileName, type: mimeType } as any);
  const { data } = await api.post<ResumeProfile>("/api/resume/analyse", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function searchJobs(linkedin: boolean, naukri: boolean) {
  const { data } = await api.post<JobListing[]>("/api/jobs/search", { linkedin, naukri });
  return data;
}

export async function applyJobs(jobUrls: string[]) {
  await api.post("/api/jobs/apply", { job_urls: jobUrls });
}

export async function applyWorkday(jobUrl: string, username: string, password: string) {
  const { data } = await api.post("/api/workday/apply", {
    job_url: jobUrl, username, password,
  });
  return data;
}

export async function getTracker() {
  const { data } = await api.get<AppliedJob[]>("/api/tracker");
  return data;
}
```

### 3.3 Migrating Each Screen

The three web pages map 1-to-1 to React Native screens. The main translation rules are:

| Web (React DOM) | React Native equivalent |
|-----------------|------------------------|
| `<div>` | `<View>` |
| `<p>`, `<span>` | `<Text>` |
| `<input>` | `<TextInput>` |
| `<button onClick>` | `<TouchableOpacity onPress>` |
| `<table>` | `<FlatList>` with row components |
| Tailwind classes | `StyleSheet.create({})` |
| `<input type="file">` | `DocumentPicker.pickSingle()` |
| `<a href target="_blank">` | `Linking.openURL()` |

**Example — ResumeJobs screen skeleton:**

```tsx
// src/screens/ResumeJobsScreen.tsx
import React, { useState } from "react";
import { View, Text, TouchableOpacity, FlatList, StyleSheet, Alert } from "react-native";
import DocumentPicker from "react-native-document-picker";
import { analyseResume, searchJobs, applyJobs, type JobListing } from "../api/client";

export default function ResumeJobsScreen() {
  const [profile, setProfile] = useState<any>(null);
  const [jobs, setJobs] = useState<JobListing[]>([]);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(false);

  async function pickAndAnalyse() {
    try {
      const file = await DocumentPicker.pickSingle({
        type: [DocumentPicker.types.pdf, DocumentPicker.types.docx],
      });
      setLoading(true);
      const result = await analyseResume(file.uri, file.name ?? "resume", file.type ?? "application/pdf");
      setProfile(result);
    } catch (e) {
      if (!DocumentPicker.isCancel(e)) Alert.alert("Error", "Failed to analyse resume");
    } finally {
      setLoading(false);
    }
  }

  async function handleSearch() {
    setLoading(true);
    try {
      setJobs(await searchJobs(true, true));
    } finally {
      setLoading(false);
    }
  }

  function toggleJob(url: string) {
    setSelected((prev) => {
      const next = new Set(prev);
      next.has(url) ? next.delete(url) : next.add(url);
      return next;
    });
  }

  return (
    <View style={styles.container}>
      <TouchableOpacity style={styles.button} onPress={pickAndAnalyse}>
        <Text style={styles.buttonText}>Upload Resume</Text>
      </TouchableOpacity>

      {profile && (
        <Text style={styles.label}>
          Analysed: {profile.name} · {profile.experience_years} yrs
        </Text>
      )}

      <TouchableOpacity style={styles.button} onPress={handleSearch} disabled={!profile || loading}>
        <Text style={styles.buttonText}>Search Jobs</Text>
      </TouchableOpacity>

      <FlatList
        data={jobs}
        keyExtractor={(item) => item.url}
        renderItem={({ item }) => (
          <TouchableOpacity
            style={[styles.jobCard, selected.has(item.url) && styles.jobCardSelected]}
            onPress={() => toggleJob(item.url)}
          >
            <Text style={styles.jobTitle}>{item.title}</Text>
            <Text style={styles.jobCompany}>{item.company} · {item.location}</Text>
            <Text style={styles.score}>Match: {item.match_score.toFixed(0)}%</Text>
          </TouchableOpacity>
        )}
      />

      {selected.size > 0 && (
        <TouchableOpacity style={styles.applyButton} onPress={() => applyJobs([...selected])}>
          <Text style={styles.buttonText}>Apply to {selected.size} job(s)</Text>
        </TouchableOpacity>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container:       { flex: 1, backgroundColor: "#0f172a", padding: 16 },
  button:          { backgroundColor: "#1d4ed8", borderRadius: 8, padding: 12, alignItems: "center", marginBottom: 12 },
  applyButton:     { backgroundColor: "#16a34a", borderRadius: 8, padding: 12, alignItems: "center", marginTop: 12 },
  buttonText:      { color: "#fff", fontWeight: "600" },
  label:           { color: "#9ca3af", marginBottom: 8 },
  jobCard:         { backgroundColor: "#1e293b", borderRadius: 8, padding: 12, marginBottom: 8 },
  jobCardSelected: { borderColor: "#3b82f6", borderWidth: 2 },
  jobTitle:        { color: "#fff", fontWeight: "600", fontSize: 14 },
  jobCompany:      { color: "#9ca3af", fontSize: 12, marginTop: 2 },
  score:           { color: "#60a5fa", fontSize: 11, marginTop: 4 },
});
```

Apply the same translation pattern to `WorkdayApplyScreen` and `TrackerScreen`, replacing DOM elements with RN components per the table above.

### 3.4 Navigation

```tsx
// src/App.tsx
import React from "react";
import { NavigationContainer } from "@react-navigation/native";
import { createBottomTabNavigator } from "@react-navigation/bottom-tabs";
import ResumeJobsScreen from "./screens/ResumeJobsScreen";
import WorkdayApplyScreen from "./screens/WorkdayApplyScreen";
import TrackerScreen from "./screens/TrackerScreen";

const Tab = createBottomTabNavigator();

export default function App() {
  return (
    <NavigationContainer>
      <Tab.Navigator
        screenOptions={{ tabBarStyle: { backgroundColor: "#0f172a" }, headerStyle: { backgroundColor: "#0f172a" } }}
      >
        <Tab.Screen name="Jobs" component={ResumeJobsScreen} />
        <Tab.Screen name="Workday" component={WorkdayApplyScreen} />
        <Tab.Screen name="Tracker" component={TrackerScreen} />
      </Tab.Navigator>
    </NavigationContainer>
  );
}
```

### 3.5 File Picker (Resume Upload)

The web app uses `<input type="file">`. React Native requires `react-native-document-picker`:

```bash
npm install react-native-document-picker
```

Usage (already shown in §3.3):

```typescript
import DocumentPicker from "react-native-document-picker";

const file = await DocumentPicker.pickSingle({
  type: [DocumentPicker.types.pdf, DocumentPicker.types.docx],
});
// file.uri — content:// URI on Android
// file.name — original filename
// file.type — MIME type
```

Pass the result directly into the `analyseResume` function shown in §3.2.

### 3.6 Backend Connectivity

The Android emulator uses `10.0.2.2` to reach the host machine's `localhost`. A physical device needs the server's LAN IP or a public URL.

```typescript
// For emulator development:
const BASE_URL = "http://10.0.2.2:8000";

// For physical device on the same Wi-Fi:
const BASE_URL = "http://192.168.1.100:8000";  // your PC's LAN IP

// For production:
const BASE_URL = "https://api.yourdomain.com";
```

Allow cleartext HTTP in `android/app/src/main/AndroidManifest.xml` during development:

```xml
<application
    android:usesCleartextTraffic="true"
    ...>
```

Remove this attribute and use HTTPS before publishing to the Play Store.

### 3.7 Build and Sign the APK

```bash
# Debug APK (development only)
cd android
./gradlew assembleDebug
# Output: android/app/build/outputs/apk/debug/app-debug.apk

# Release APK (requires a keystore)
keytool -genkeypair -v -storetype PKCS12 -keystore jbsearch.keystore \
        -alias jbsearch -keyalg RSA -keysize 2048 -validity 10000

# Add to android/gradle.properties:
# MYAPP_UPLOAD_STORE_FILE=jbsearch.keystore
# MYAPP_UPLOAD_KEY_ALIAS=jbsearch
# MYAPP_UPLOAD_STORE_PASSWORD=<password>
# MYAPP_UPLOAD_KEY_PASSWORD=<password>

./gradlew assembleRelease
# Output: android/app/build/outputs/apk/release/app-release.apk
```

---

## 4. Strategy B — WebView Wrapper

This is the fastest path if you want an APK quickly without rewriting the UI.

### 4.1 Create the Android Project

In Android Studio: **File → New → New Project → Empty Views Activity**.

- Package name: `com.yourname.jbsearch`
- Language: Kotlin
- Minimum SDK: API 26

### 4.2 Add WebView Activity

Replace `app/src/main/res/layout/activity_main.xml`:

```xml
<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:orientation="vertical">

    <WebView
        android:id="@+id/webView"
        android:layout_width="match_parent"
        android:layout_height="match_parent" />

</LinearLayout>
```

Replace `MainActivity.kt`:

```kotlin
package com.yourname.jbsearch

import android.os.Bundle
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.appcompat.app.AppCompatActivity

class MainActivity : AppCompatActivity() {
    private lateinit var webView: WebView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        webView = findViewById(R.id.webView)
        webView.webViewClient = WebViewClient()          // opens links in app, not browser

        val settings: WebSettings = webView.settings
        settings.javaScriptEnabled = true
        settings.domStorageEnabled = true
        settings.allowFileAccess = true
        settings.loadWithOverviewMode = true
        settings.useWideViewPort = true

        // Point to your deployed frontend (must be HTTPS for Play Store)
        webView.loadUrl("https://your-frontend.yourdomain.com")
    }

    // Handle back button inside WebView
    override fun onBackPressed() {
        if (webView.canGoBack()) webView.goBack() else super.onBackPressed()
    }
}
```

Add permissions in `AndroidManifest.xml`:

```xml
<uses-permission android:name="android.permission.INTERNET" />
```

### 4.3 Run the Backend

Before installing the WebView APK:

1. Deploy FastAPI to a VPS (see [§5.1](#51-remote-server-recommended)).
2. Build the React frontend:
   ```bash
   cd frontend && npm run build
   ```
3. Serve the `dist/` directory from the same server (nginx, Caddy, etc.).
4. Update `webView.loadUrl(...)` to your server's HTTPS URL.

### 4.4 Build the APK

In Android Studio: **Build → Generate Signed Bundle / APK → APK**.

Or via CLI:

```bash
./gradlew assembleRelease
```

---

## 5. Backend Deployment Options

### 5.1 Remote Server (Recommended)

A Linux VPS with at least 16 GB RAM is recommended for Ollama + Playwright.

```bash
# On the server
git clone https://github.com/SreenathKalarickal/jb-search.git
cd jb-search
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
playwright install chromium --with-deps

# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.2
ollama pull nomic-embed-text

# Run backend (use a process manager like systemd or supervisord in production)
jb-search
```

Serve the React frontend with nginx pointing at `frontend/dist/`:

```nginx
server {
    listen 443 ssl;
    server_name your-frontend.yourdomain.com;

    root /home/ubuntu/jb-search/frontend/dist;
    index index.html;
    try_files $uri /index.html;

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
    }
}
```

Update `frontend/src/api/client.ts` to use `/api/` (relative) so both the web app and API are served from the same origin.

### 5.2 On-Device with Termux

For personal/experimental use only — not suitable for production.

```bash
# In Termux on Android
pkg install python nodejs
pip install fastapi uvicorn pdfplumber python-docx peewee
# Note: Ollama and Playwright are NOT available in Termux
# The LLM and scraping features will not function on-device
```

This gives you only the tracker and manual-apply features. Resume analysis and job search require the full server-side stack.

---

## 6. Android Permissions

Add these to `android/app/src/main/AndroidManifest.xml` (Strategy A) or the Kotlin project's manifest (Strategy B):

```xml
<!-- Required -->
<uses-permission android:name="android.permission.INTERNET" />
<uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE"
    android:maxSdkVersion="32" />
<uses-permission android:name="android.permission.READ_MEDIA_DOCUMENTS" />

<!-- Android 13+ file access -->
<uses-permission android:name="android.permission.READ_MEDIA_IMAGES" />

<!-- Optional: If user wants to save tracker data locally -->
<uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE"
    android:maxSdkVersion="28" />
```

Request `READ_EXTERNAL_STORAGE` / `READ_MEDIA_DOCUMENTS` at runtime before calling DocumentPicker:

```typescript
import { PermissionsAndroid, Platform } from "react-native";

async function requestFilePermission() {
  if (Platform.OS !== "android") return true;
  if (Platform.Version >= 33) return true;        // handled by document picker on API 33+
  const granted = await PermissionsAndroid.request(
    PermissionsAndroid.PERMISSIONS.READ_EXTERNAL_STORAGE
  );
  return granted === PermissionsAndroid.RESULTS.GRANTED;
}
```

---

## 7. Feature Mapping: Web → Android

| Feature | Web implementation | Android (Strategy A) |
|---------|-------------------|---------------------|
| Resume upload | `<input type="file">` in [ResumeJobs.tsx](frontend/src/pages/ResumeJobs.tsx) | `react-native-document-picker` |
| Navigation | React Router sidebar in [Layout.tsx](frontend/src/components/Layout.tsx) | `@react-navigation/bottom-tabs` |
| Job cards with checkbox | `<div>` + `<input type="checkbox">` | `FlatList` + `TouchableOpacity` |
| External job URL | `<a target="_blank">` | `Linking.openURL()` |
| Workday form | DOM inputs in [WorkdayApply.tsx](frontend/src/pages/WorkdayApply.tsx) | `TextInput` components |
| Tracker table | `<table>` in [Tracker.tsx](frontend/src/pages/Tracker.tsx) | `FlatList` with row components |
| Tailwind styling | Utility classes | `StyleSheet.create()` |
| API calls | Axios in [client.ts](frontend/src/api/client.ts) | Same Axios code, updated BASE_URL |
| Browser automation (Playwright) | Runs on backend server | Unchanged — stays server-side |
| LLM inference (Ollama) | Runs on backend server | Unchanged — stays server-side |

---

## 8. Known Limitations

| Limitation | Detail |
|-----------|--------|
| **Workday browser window** | The Workday agent opens a visible Chromium window (`headless=False`) for CAPTCHA/MFA handling. On Android, this must happen on the server; the user watches the Workday automation via status messages in the app, not a visible browser. |
| **Ollama RAM requirement** | Llama 3.2 needs ~6 GB RAM; nomic-embed-text needs ~1 GB. A phone cannot run these models. The backend must stay on a server. |
| **LinkedIn scraper rate limits** | `linkedin-jobs-scraper` triggers LinkedIn bot detection. A long-lived server with cookie persistence works better than a residential Android IP. |
| **Play Store policy** | Publishing an automated job application tool on the Play Store may conflict with Google Play's policy on apps that automate actions on behalf of users. Side-loading the APK (direct install) avoids this. |
| **File URI differences** | On Android, `DocumentPicker` returns a `content://` URI. The Axios multipart upload handles this correctly when the file is passed as `{ uri, name, type }` — no further conversion needed. |
| **HTTPS requirement** | Android 9+ blocks cleartext HTTP by default. Use HTTPS for your server in production and remove `usesCleartextTraffic="true"` from the manifest. |
