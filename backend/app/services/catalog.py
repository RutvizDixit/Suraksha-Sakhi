"""Catalog of standard Android/iOS permissions, app categories, and real privacy-respecting alternatives."""

from __future__ import annotations

PERMISSION_CATALOG: dict[str, dict] = {
    "ACCESS_FINE_LOCATION": {
        "label": "Precise Location (GPS)",
        "sensitivity": "high",
        "risk_weight": 18,
        "typical_categories": {"Navigation & Maps", "Food Delivery & Mobility", "Ride Hailing", "Weather"},
        "revocation_tip": "Settings > Apps > [App Name] > Permissions > Location > Select 'Don't allow' or 'Approximate only'.",
    },
    "ACCESS_COARSE_LOCATION": {
        "label": "Approximate Location",
        "sensitivity": "medium",
        "risk_weight": 10,
        "typical_categories": {"Navigation & Maps", "Food Delivery & Mobility", "Shopping & E-Commerce", "Weather", "Payments & Finance"},
        "revocation_tip": "Settings > Apps > [App Name] > Permissions > Location > Disable 'Use precise location' or choose 'Don't allow'.",
    },
    "READ_CONTACTS": {
        "label": "Contacts List",
        "sensitivity": "high",
        "risk_weight": 20,
        "typical_categories": {"Messaging & Social", "Dialer & Contacts", "Payments & Finance"},
        "revocation_tip": "Settings > Apps > [App Name] > Permissions > Contacts > Select 'Don't allow'.",
    },
    "READ_SMS": {
        "label": "Read SMS / OTP Messages",
        "sensitivity": "high",
        "risk_weight": 22,
        "typical_categories": {"Messaging & Social", "Payments & Finance"},
        "revocation_tip": "Settings > Apps > [App Name] > Permissions > SMS > Select 'Don't allow'. Prefer SMS Retriever API instead.",
    },
    "READ_CALL_LOG": {
        "label": "Call History & Logs",
        "sensitivity": "high",
        "risk_weight": 22,
        "typical_categories": {"Dialer & Contacts"},
        "revocation_tip": "Settings > Apps > [App Name] > Permissions > Call logs > Select 'Don't allow'.",
    },
    "CAMERA": {
        "label": "Camera",
        "sensitivity": "medium",
        "risk_weight": 12,
        "typical_categories": {"Messaging & Social", "Payments & Finance", "Photography & Scanner", "Shopping & E-Commerce", "Health & Fitness"},
        "revocation_tip": "Settings > Apps > [App Name] > Permissions > Camera > Choose 'Ask every time' or 'Don't allow'.",
    },
    "RECORD_AUDIO": {
        "label": "Microphone / Audio Recording",
        "sensitivity": "high",
        "risk_weight": 18,
        "typical_categories": {"Messaging & Social", "Voice & Music", "Health & Fitness"},
        "revocation_tip": "Settings > Apps > [App Name] > Permissions > Microphone > Choose 'Ask every time' or 'Don't allow'.",
    },
    "READ_MEDIA_IMAGES": {
        "label": "Photos & Storage Media",
        "sensitivity": "medium",
        "risk_weight": 12,
        "typical_categories": {"Messaging & Social", "Photography & Scanner", "Shopping & E-Commerce", "Food Delivery & Mobility"},
        "revocation_tip": "Settings > Apps > [App Name] > Permissions > Photos and videos > Limit access or choose 'Don't allow'.",
    },
    "BODY_SENSORS": {
        "label": "Health & Body Sensors",
        "sensitivity": "high",
        "risk_weight": 16,
        "typical_categories": {"Health & Fitness"},
        "revocation_tip": "Settings > Apps > [App Name] > Permissions > Body sensors > Select 'Don't allow'.",
    },
    "BLUETOOTH_SCAN": {
        "label": "Nearby Devices / Bluetooth",
        "sensitivity": "medium",
        "risk_weight": 10,
        "typical_categories": {"Health & Fitness", "Navigation & Maps", "Voice & Music", "General Utility"},
        "revocation_tip": "Settings > Apps > [App Name] > Permissions > Nearby devices > Select 'Don't allow'.",
    },
    "POST_NOTIFICATIONS": {
        "label": "Notifications",
        "sensitivity": "low",
        "risk_weight": 4,
        "typical_categories": {
            "Messaging & Social", "Payments & Finance", "Food Delivery & Mobility",
            "Shopping & E-Commerce", "Health & Fitness", "Education", "Navigation & Maps",
        },
        "revocation_tip": "Settings > Apps > [App Name] > Notifications > Turn off promotional or all notifications.",
    },
    "GET_ACCOUNTS": {
        "label": "Device Accounts & Identity",
        "sensitivity": "medium",
        "risk_weight": 12,
        "typical_categories": {"Messaging & Social", "Payments & Finance", "Education", "Shopping & E-Commerce"},
        "revocation_tip": "Settings > Passwords & accounts > Remove unnecessary linked accounts for this app.",
    },
}

APP_CATEGORIES: list[str] = [
    "General Utility",
    "Payments & Finance",
    "Food Delivery & Mobility",
    "Messaging & Social",
    "Shopping & E-Commerce",
    "Health & Fitness",
    "Education",
    "Photography & Scanner",
    "Navigation & Maps",
    "Dialer & Contacts",
]

ALTERNATIVE_APPS_DB: dict[str, list[dict]] = {
    "General Utility": [
        {
            "name": "Simple Mobile Tools / Fossify Utilities (Open Source)",
            "category": "General Utility",
            "indicative_score": 14,
            "highlights": [
                "Offline-first operation with zero advertising SDKs",
                "Requests only strictly essential hardware permissions",
                "Auditable open-source codebase",
            ],
            "comparison_note": "Avoids background location, contacts, and third-party ad-network sharing.",
        },
        {
            "name": "Built-in OS System Tools",
            "category": "General Utility",
            "indicative_score": 10,
            "highlights": [
                "Native Android/iOS OS capabilities without extra third-party policies",
                "No external analytics SDK footprint",
            ],
            "comparison_note": "Minimizes third-party data processor exposure for basic utilities.",
        },
    ],
    "Payments & Finance": [
        {
            "name": "BHIM UPI (NPCI Official)",
            "category": "Payments & Finance",
            "indicative_score": 28,
            "highlights": [
                "Focused strictly on UPI payment rails without ad-broker sharing",
                "Clear regulatory retention aligned with RBI/NPCI mandates",
            ],
            "comparison_note": "Comparatively minimal ad-tech profiling compared to commercial multi-service wallets.",
        },
        {
            "name": "Direct Bank Mobile App",
            "category": "Payments & Finance",
            "indicative_score": 32,
            "highlights": [
                "Direct regulated banking relationship without third-party cross-sell SDKs",
                "Formal statutory grievance redressal under RBI & DPDP",
            ],
            "comparison_note": "Reduces intermediary data sharing across external marketing affiliates.",
        },
    ],
    "Food Delivery & Mobility": [
        {
            "name": "ONDC Buyer Apps (Minimal-Permission Mode)",
            "category": "Food Delivery & Mobility",
            "indicative_score": 36,
            "highlights": [
                "Operates without mandatory contact-list syncing or background microphone access",
                "Allows manual address pin without continuous background GPS",
            ],
            "comparison_note": "Avoids social-graph harvesting and unnecessary media/audio permissions.",
        },
        {
            "name": "Mobile Web Ordering (Browser Sandbox)",
            "category": "Food Delivery & Mobility",
            "indicative_score": 30,
            "highlights": [
                "Isolates delivery session in browser without persistent device permissions",
                "No access to device contacts, photos, or background location",
            ],
            "comparison_note": "Prevents persistent native permission exposure on your handset.",
        },
    ],
    "Messaging & Social": [
        {
            "name": "Signal Private Messenger",
            "category": "Messaging & Social",
            "indicative_score": 15,
            "highlights": [
                "End-to-end encrypted messaging with minimal metadata retention",
                "No ad-tech SDKs or behavioral profiling",
            ],
            "comparison_note": "Significantly lower declared data collection and sharing footprint.",
        },
        {
            "name": "Element (Matrix Open Protocol)",
            "category": "Messaging & Social",
            "indicative_score": 22,
            "highlights": [
                "Decentralized open-standard messaging with optional server choice",
                "No third-party behavioral ad monetization",
            ],
            "comparison_note": "Reduces centralized platform profiling and contact-graph lock-in.",
        },
    ],
    "Shopping & E-Commerce": [
        {
            "name": "Browser Private Tab Shopping (Web Storefront)",
            "category": "Shopping & E-Commerce",
            "indicative_score": 26,
            "highlights": [
                "Eliminates native access to contacts, camera, and background location",
                "Allows clearing cookies/session storage after checkout",
            ],
            "comparison_note": "Limits persistent device-level tracking compared to native shopping apps.",
        },
        {
            "name": "ONDC Open Network Storefronts",
            "category": "Shopping & E-Commerce",
            "indicative_score": 34,
            "highlights": [
                "Interoperable commerce without mandatory ad-profiling lock-in",
                "Reduced cross-app behavioural tracking",
            ],
            "comparison_note": "Offers lighter consent footprint than ad-heavy marketplace ecosystems.",
        },
    ],
    "Health & Fitness": [
        {
            "name": "Gadgetbridge (Open-Source Wearable Companion)",
            "category": "Health & Fitness",
            "indicative_score": 16,
            "highlights": [
                "Stores wearable health data locally on device without cloud ad tracking",
                "No third-party analytics or marketing SDKs",
            ],
            "comparison_note": "Stronger local control over sensitive body sensor and wellness metrics.",
        },
        {
            "name": "ABHA / National Digital Health Locker (Consent-Managed)",
            "category": "Health & Fitness",
            "indicative_score": 24,
            "highlights": [
                "Explicit per-record consent architecture for Indian health records",
                "No commercial behavioural ad-broker monetization",
            ],
            "comparison_note": "Separates clinical health records from consumer wellness ad networks.",
        },
    ],
    "Education": [
        {
            "name": "DIKSHA (NCERT / Ministry of Education)",
            "category": "Education",
            "indicative_score": 20,
            "highlights": [
                "Public digital infrastructure with zero commercial ad networks",
                "Works without contacts, SMS, or continuous location tracking",
            ],
            "comparison_note": "Avoids commercial student profiling and ad-tech SDKs.",
        },
        {
            "name": "Khan Academy (Non-Profit Learning)",
            "category": "Education",
            "indicative_score": 24,
            "highlights": [
                "No behavioral advertising or third-party data broker monetization",
                "Minimal device permission requirements",
            ],
            "comparison_note": "Stronger student privacy posture than ad-supported ed-tech apps.",
        },
    ],
    "Photography & Scanner": [
        {
            "name": "OpenScan / FairScan (Open-Source Document Scanner)",
            "category": "Photography & Scanner",
            "indicative_score": 14,
            "highlights": [
                "On-device PDF scanning with zero cloud upload or analytics trackers",
                "Requests only camera/storage access when actively scanning",
            ],
            "comparison_note": "Keeps scanned Aadhaar/PAN/personal documents off third-party ad servers.",
        },
        {
            "name": "DigiLocker Built-in Document Access",
            "category": "Photography & Scanner",
            "indicative_score": 22,
            "highlights": [
                "Direct verified document issuance without third-party scanner SDKs",
                "Governed by Indian public digital infrastructure standards",
            ],
            "comparison_note": "Reduces need to scan and store sensitive IDs in third-party apps.",
        },
    ],
    "Navigation & Maps": [
        {
            "name": "Organic Maps (Offline OpenStreetMap)",
            "category": "Navigation & Maps",
            "indicative_score": 12,
            "highlights": [
                "100% offline maps with zero tracking, accounts, or analytics SDKs",
                "Location used strictly locally while navigating",
            ],
            "comparison_note": "Eliminates continuous location-history profiling and ad attribution.",
        },
        {
            "name": "OsmAnd (Open-Source Navigation)",
            "category": "Navigation & Maps",
            "indicative_score": 16,
            "highlights": [
                "Local route calculation without uploading trip history to ad servers",
                "Granular privacy & offline map controls",
            ],
            "comparison_note": "Protects home/work travel patterns from third-party monetization.",
        },
    ],
    "Dialer & Contacts": [
        {
            "name": "Fossify Phone & Contacts (Open Source)",
            "category": "Dialer & Contacts",
            "indicative_score": 12,
            "highlights": [
                "No internet permission; contacts & call logs never leave your device",
                "Zero crowd-sourced phonebook uploading",
            ],
            "comparison_note": "Prevents your entire address book from being synced to external lookup servers.",
        },
        {
            "name": "Default OS Stock Dialer (Offline Caller ID)",
            "category": "Dialer & Contacts",
            "indicative_score": 22,
            "highlights": [
                "System-level call handling without third-party data broker sharing",
                "Optional cloud spam lookup can be disabled in settings",
            ],
            "comparison_note": "Avoids commercial third-party contact-directory scraping.",
        },
    ],
}
