"""Browser settings: four bookmarks, no search engine, no way to the outside."""
import json, os, sys
B = [("House pages", "https://house.orrisford-museum.internal/"), ("Museum website", "https://www.orrisford-museum.org/"), ("Varrow & Pike", "https://www.varrow-pike.com/"), ("Courier", "https://www.orris-courier.com/")]
mine = os.environ.get("DESK_BOOKMARKS", "").split("|"); B = list(zip(mine[::2], mine[1::2])) or B          # those of another desk (desk.env of the package)
print(json.dumps({"policies": {"DisableTelemetry": True, "DisableFirefoxStudies": True, "DontCheckDefaultBrowser": True, "DisableAppUpdate": True, "OverrideFirstRunPage": "", "OverridePostUpdatePage": "", "NoDefaultBookmarks": True, "OfferToSaveLogins": False, "PasswordManagerEnabled": False, "DisableDeveloperTools": True,
    "DisableFirefoxAccounts": True, "DNSOverHTTPS": {"Enabled": False}, "BlockAboutConfig": True, "BlockAboutProfiles": True, "Certificates": {"Install": ["/run/desk/ca.crt"]}, "InstallAddonsPermission": {"Default": False}, "PromptForDownloadLocation": False, "DisableProfileImport": True,
    "Permissions": {k: {"BlockNewRequests": True} for k in ("Camera", "Microphone", "Location", "Notifications")}, "SearchEngines": {"PreventInstalls": True, "Remove": ["Google", "Bing", "DuckDuckGo", "Amazon.com", "eBay", "Perplexity"]},
    "UserMessaging": {"ExtensionRecommendations": False, "FeatureRecommendations": False, "SkipOnboarding": True, "MoreFromMozilla": False, "FirefoxLabs": False}, "Bookmarks": [{"Title": t, "URL": u, "Placement": "toolbar"} for t, u in B]}}), file=sys.stdout)
