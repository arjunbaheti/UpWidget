#!/usr/bin/env python3
"""Generate a minimal, correct project.pbxproj for the UpWidget app + widget extension.

Two targets:
  - UpWidget (macOS SwiftUI app)
  - UpWidgetExtension (WidgetKit extension), embedded in the app

Shared Swift sources compiled into BOTH targets. Stable IDs so refs never mismatch.
"""
import hashlib

def oid(name: str) -> str:
    """Deterministic 24-hex-char object id from a name."""
    return hashlib.sha1(name.encode()).hexdigest()[:24].upper()

# ---- inputs -----------------------------------------------------------------
SHARED = ["UpModels.swift", "Keychain.swift", "FeedCache.swift", "UpAPI.swift"]
APP_SRC = ["UpWidgetApp.swift", "ContentView.swift"]
EXT_SRC = ["UpWidgetBundle.swift", "Provider.swift", "UpTransactionsWidget.swift"]

# File references (path relative to group). group path set via PBXGroup.
def file_ref(name, ftype):
    return oid("fileref:" + name), name, ftype

refs = {}
def ref(name, ftype):
    i = oid("fileref:" + name)
    refs[i] = (name, ftype)
    return i

# source files
for n in SHARED + APP_SRC + EXT_SRC:
    ref(n, "sourcecode.swift")

APP_ENT = ref("UpWidget.entitlements", "text.plist.entitlements")
EXT_ENT = ref("UpWidgetExtension.entitlements", "text.plist.entitlements")
EXT_INFO = ref("Info.plist", "text.plist.xml")
APP_ASSETS = ref("Assets.xcassets", "folder.assetcatalog")           # app
EXT_ASSETS_ID = oid("fileref:ext/Assets.xcassets")                   # ext (same name, diff id)
refs[EXT_ASSETS_ID] = ("Assets.xcassets", "folder.assetcatalog")
PREVIEW = oid("fileref:Preview Content")
refs[PREVIEW] = ("Preview Content", "folder")

APP_PRODUCT = oid("product:UpWidget.app")
EXT_PRODUCT = oid("product:UpWidgetExtension.appex")

# ---- build files (PBXBuildFile) ---------------------------------------------
# a source may be built in more than one target → unique build-file id per (file,target)
buildfiles = []  # (id, fileref, comment)
def bf(fileref_id, target_tag, comment):
    i = oid(f"buildfile:{fileref_id}:{target_tag}")
    entry = (i, fileref_id, comment)
    buildfiles.append(entry)
    return entry

app_sources_bf = []
ext_sources_bf = []
for n in APP_SRC + SHARED:
    app_sources_bf.append(bf(oid("fileref:" + n), "app", n))
for n in EXT_SRC + SHARED:
    ext_sources_bf.append(bf(oid("fileref:" + n), "ext", n))

app_res_bf = [bf(APP_ASSETS, "app", "Assets.xcassets"),
              bf(PREVIEW, "app", "Preview Content")]
ext_res_bf = [bf(EXT_ASSETS_ID, "ext", "Assets.xcassets")]

# embed appex into app
EMBED_BF = oid("buildfile:embed-appex")
APPEX_IN_APP_BF = EMBED_BF

# ---- phases / targets / config ids ------------------------------------------
PROJECT = oid("project")
APP_TARGET = oid("target:app")
EXT_TARGET = oid("target:ext")
APP_SOURCES_PHASE = oid("phase:app:sources")
APP_RES_PHASE = oid("phase:app:resources")
APP_FRAMEWORKS_PHASE = oid("phase:app:frameworks")
APP_EMBED_PHASE = oid("phase:app:embed")
EXT_SOURCES_PHASE = oid("phase:ext:sources")
EXT_RES_PHASE = oid("phase:ext:resources")
EXT_FRAMEWORKS_PHASE = oid("phase:ext:frameworks")

MAIN_GROUP = oid("group:main")
SHARED_GROUP = oid("group:shared")
APP_GROUP = oid("group:app")
EXT_GROUP = oid("group:ext")
PRODUCTS_GROUP = oid("group:products")

APP_DEP = oid("dep:app->ext")
APP_DEP_PROXY = oid("depproxy:app->ext")

PROJ_CFG_LIST = oid("cfglist:project")
APP_CFG_LIST = oid("cfglist:app")
EXT_CFG_LIST = oid("cfglist:ext")
PROJ_DEBUG = oid("cfg:proj:debug")
PROJ_RELEASE = oid("cfg:proj:release")
APP_DEBUG = oid("cfg:app:debug")
APP_RELEASE = oid("cfg:app:release")
EXT_DEBUG = oid("cfg:ext:debug")
EXT_RELEASE = oid("cfg:ext:release")

# ---- emit -------------------------------------------------------------------
L = []
def w(s=""): L.append(s)

w("// !$*UTF8*$!")
w("{")
w("\tarchiveVersion = 1;")
w("\tclasses = {};")
w("\tobjectVersion = 56;")
w("\tobjects = {")

# PBXBuildFile
w("\n/* Begin PBXBuildFile section */")
for i, fref, comment in buildfiles:
    w(f"\t\t{i} /* {comment} */ = {{isa = PBXBuildFile; fileRef = {fref} /* {comment} */; }};")
w(f"\t\t{EMBED_BF} /* UpWidgetExtension.appex in Embed Foundation Extensions */ = {{isa = PBXBuildFile; fileRef = {EXT_PRODUCT} /* UpWidgetExtension.appex */; settings = {{ATTRIBUTES = (RemoveHeadersOnCopy, ); }}; }};")
w("/* End PBXBuildFile section */")

# PBXContainerItemProxy
w("\n/* Begin PBXContainerItemProxy section */")
w(f"\t\t{APP_DEP_PROXY} /* PBXContainerItemProxy */ = {{")
w("\t\t\tisa = PBXContainerItemProxy;")
w(f"\t\t\tcontainerPortal = {PROJECT} /* Project object */;")
w("\t\t\tproxyType = 1;")
w(f"\t\t\tremoteGlobalIDString = {EXT_TARGET};")
w("\t\t\tremoteInfo = UpWidgetExtension;")
w("\t\t};")
w("/* End PBXContainerItemProxy section */")

# PBXFileReference
w("\n/* Begin PBXFileReference section */")
def fileref_line(i, name, ftype, extra=""):
    return f"\t\t{i} /* {name} */ = {{isa = PBXFileReference; lastKnownFileType = {ftype}; path = \"{name}\"; sourceTree = \"<group>\"; {extra}}};"
for i, (name, ftype) in refs.items():
    w(fileref_line(i, name, ftype))
w(f"\t\t{APP_PRODUCT} /* UpWidget.app */ = {{isa = PBXFileReference; explicitFileType = wrapper.application; includeInIndex = 0; path = UpWidget.app; sourceTree = BUILT_PRODUCTS_DIR; }};")
w(f"\t\t{EXT_PRODUCT} /* UpWidgetExtension.appex */ = {{isa = PBXFileReference; explicitFileType = \"wrapper.app-extension\"; includeInIndex = 0; path = UpWidgetExtension.appex; sourceTree = BUILT_PRODUCTS_DIR; }};")
w("/* End PBXFileReference section */")

# PBXFrameworksBuildPhase
w("\n/* Begin PBXFrameworksBuildPhase section */")
for phase in (APP_FRAMEWORKS_PHASE, EXT_FRAMEWORKS_PHASE):
    w(f"\t\t{phase} /* Frameworks */ = {{")
    w("\t\t\tisa = PBXFrameworksBuildPhase;")
    w("\t\t\tbuildActionMask = 2147483647;")
    w("\t\t\tfiles = ();")
    w("\t\t\trunOnlyForDeploymentPostprocessing = 0;")
    w("\t\t};")
w("/* End PBXFrameworksBuildPhase section */")

# PBXGroup
w("\n/* Begin PBXGroup section */")
# main
w(f"\t\t{MAIN_GROUP} = {{")
w("\t\t\tisa = PBXGroup;")
w("\t\t\tchildren = (")
w(f"\t\t\t\t{SHARED_GROUP} /* Shared */,")
w(f"\t\t\t\t{APP_GROUP} /* UpWidget */,")
w(f"\t\t\t\t{EXT_GROUP} /* UpWidgetExtension */,")
w(f"\t\t\t\t{PRODUCTS_GROUP} /* Products */,")
w("\t\t\t);")
w("\t\t\tsourceTree = \"<group>\";")
w("\t\t};")
# shared
w(f"\t\t{SHARED_GROUP} /* Shared */ = {{")
w("\t\t\tisa = PBXGroup;")
w("\t\t\tchildren = (")
for n in SHARED:
    w(f"\t\t\t\t{oid('fileref:'+n)} /* {n} */,")
w("\t\t\t);")
w("\t\t\tpath = Shared;")
w("\t\t\tsourceTree = \"<group>\";")
w("\t\t};")
# app
w(f"\t\t{APP_GROUP} /* UpWidget */ = {{")
w("\t\t\tisa = PBXGroup;")
w("\t\t\tchildren = (")
for n in APP_SRC:
    w(f"\t\t\t\t{oid('fileref:'+n)} /* {n} */,")
w(f"\t\t\t\t{APP_ASSETS} /* Assets.xcassets */,")
w(f"\t\t\t\t{APP_ENT} /* UpWidget.entitlements */,")
w(f"\t\t\t\t{PREVIEW} /* Preview Content */,")
w("\t\t\t);")
w("\t\t\tpath = UpWidget;")
w("\t\t\tsourceTree = \"<group>\";")
w("\t\t};")
# ext
w(f"\t\t{EXT_GROUP} /* UpWidgetExtension */ = {{")
w("\t\t\tisa = PBXGroup;")
w("\t\t\tchildren = (")
for n in EXT_SRC:
    w(f"\t\t\t\t{oid('fileref:'+n)} /* {n} */,")
w(f"\t\t\t\t{EXT_ASSETS_ID} /* Assets.xcassets */,")
w(f"\t\t\t\t{EXT_INFO} /* Info.plist */,")
w(f"\t\t\t\t{EXT_ENT} /* UpWidgetExtension.entitlements */,")
w("\t\t\t);")
w("\t\t\tpath = UpWidgetExtension;")
w("\t\t\tsourceTree = \"<group>\";")
w("\t\t};")
# products
w(f"\t\t{PRODUCTS_GROUP} /* Products */ = {{")
w("\t\t\tisa = PBXGroup;")
w("\t\t\tchildren = (")
w(f"\t\t\t\t{APP_PRODUCT} /* UpWidget.app */,")
w(f"\t\t\t\t{EXT_PRODUCT} /* UpWidgetExtension.appex */,")
w("\t\t\t);")
w("\t\t\tname = Products;")
w("\t\t\tsourceTree = \"<group>\";")
w("\t\t};")
w("/* End PBXGroup section */")

# PBXNativeTarget
w("\n/* Begin PBXNativeTarget section */")
# app
w(f"\t\t{APP_TARGET} /* UpWidget */ = {{")
w("\t\t\tisa = PBXNativeTarget;")
w(f"\t\t\tbuildConfigurationList = {APP_CFG_LIST} /* Build configuration list for PBXNativeTarget \"UpWidget\" */;")
w("\t\t\tbuildPhases = (")
w(f"\t\t\t\t{APP_SOURCES_PHASE} /* Sources */,")
w(f"\t\t\t\t{APP_FRAMEWORKS_PHASE} /* Frameworks */,")
w(f"\t\t\t\t{APP_RES_PHASE} /* Resources */,")
w(f"\t\t\t\t{APP_EMBED_PHASE} /* Embed Foundation Extensions */,")
w("\t\t\t);")
w("\t\t\tbuildRules = ();")
w("\t\t\tdependencies = (")
w(f"\t\t\t\t{APP_DEP} /* PBXTargetDependency */,")
w("\t\t\t);")
w("\t\t\tname = UpWidget;")
w("\t\t\tproductName = UpWidget;")
w(f"\t\t\tproductReference = {APP_PRODUCT} /* UpWidget.app */;")
w("\t\t\tproductType = \"com.apple.product-type.application\";")
w("\t\t};")
# ext
w(f"\t\t{EXT_TARGET} /* UpWidgetExtension */ = {{")
w("\t\t\tisa = PBXNativeTarget;")
w(f"\t\t\tbuildConfigurationList = {EXT_CFG_LIST} /* Build configuration list for PBXNativeTarget \"UpWidgetExtension\" */;")
w("\t\t\tbuildPhases = (")
w(f"\t\t\t\t{EXT_SOURCES_PHASE} /* Sources */,")
w(f"\t\t\t\t{EXT_FRAMEWORKS_PHASE} /* Frameworks */,")
w(f"\t\t\t\t{EXT_RES_PHASE} /* Resources */,")
w("\t\t\t);")
w("\t\t\tbuildRules = ();")
w("\t\t\tdependencies = ();")
w("\t\t\tname = UpWidgetExtension;")
w("\t\t\tproductName = UpWidgetExtension;")
w(f"\t\t\tproductReference = {EXT_PRODUCT} /* UpWidgetExtension.appex */;")
w("\t\t\tproductType = \"com.apple.product-type.app-extension\";")
w("\t\t};")
w("/* End PBXNativeTarget section */")

# PBXProject
w("\n/* Begin PBXProject section */")
w(f"\t\t{PROJECT} /* Project object */ = {{")
w("\t\t\tisa = PBXProject;")
w("\t\t\tattributes = {")
w("\t\t\t\tBuildIndependentTargetsInParallel = 1;")
w("\t\t\t\tLastSwiftUpdateCheck = 1600;")
w("\t\t\t\tLastUpgradeCheck = 1600;")
w("\t\t\t\tTargetAttributes = {")
w(f"\t\t\t\t\t{APP_TARGET} = {{CreatedOnToolsVersion = 16.0;}};")
w(f"\t\t\t\t\t{EXT_TARGET} = {{CreatedOnToolsVersion = 16.0;}};")
w("\t\t\t\t};")
w("\t\t\t};")
w(f"\t\t\tbuildConfigurationList = {PROJ_CFG_LIST} /* Build configuration list for PBXProject \"UpWidget\" */;")
w("\t\t\tcompatibilityVersion = \"Xcode 14.0\";")
w("\t\t\tdevelopmentRegion = en;")
w("\t\t\thasScannedForEncodings = 0;")
w("\t\t\tknownRegions = (en, Base, );")
w(f"\t\t\tmainGroup = {MAIN_GROUP};")
w(f"\t\t\tproductRefGroup = {PRODUCTS_GROUP} /* Products */;")
w("\t\t\tprojectDirPath = \"\";")
w("\t\t\tprojectRoot = \"\";")
w("\t\t\ttargets = (")
w(f"\t\t\t\t{APP_TARGET} /* UpWidget */,")
w(f"\t\t\t\t{EXT_TARGET} /* UpWidgetExtension */,")
w("\t\t\t);")
w("\t\t};")
w("/* End PBXProject section */")

# PBXResourcesBuildPhase
w("\n/* Begin PBXResourcesBuildPhase section */")
def res_phase(pid, bfs):
    w(f"\t\t{pid} /* Resources */ = {{")
    w("\t\t\tisa = PBXResourcesBuildPhase;")
    w("\t\t\tbuildActionMask = 2147483647;")
    w("\t\t\tfiles = (")
    for i, _, c in bfs:
        w(f"\t\t\t\t{i} /* {c} */,")
    w("\t\t\t);")
    w("\t\t\trunOnlyForDeploymentPostprocessing = 0;")
    w("\t\t};")
res_phase(APP_RES_PHASE, app_res_bf)
res_phase(EXT_RES_PHASE, ext_res_bf)
w("/* End PBXResourcesBuildPhase section */")

# PBXCopyFilesBuildPhase (embed appex)
w("\n/* Begin PBXCopyFilesBuildPhase section */")
w(f"\t\t{APP_EMBED_PHASE} /* Embed Foundation Extensions */ = {{")
w("\t\t\tisa = PBXCopyFilesBuildPhase;")
w("\t\t\tbuildActionMask = 2147483647;")
w("\t\t\tdstPath = \"\";")
w("\t\t\tdstSubfolderSpec = 13;")
w("\t\t\tfiles = (")
w(f"\t\t\t\t{EMBED_BF} /* UpWidgetExtension.appex in Embed Foundation Extensions */,")
w("\t\t\t);")
w("\t\t\tname = \"Embed Foundation Extensions\";")
w("\t\t\trunOnlyForDeploymentPostprocessing = 0;")
w("\t\t};")
w("/* End PBXCopyFilesBuildPhase section */")

# PBXSourcesBuildPhase
w("\n/* Begin PBXSourcesBuildPhase section */")
def src_phase(pid, bfs):
    w(f"\t\t{pid} /* Sources */ = {{")
    w("\t\t\tisa = PBXSourcesBuildPhase;")
    w("\t\t\tbuildActionMask = 2147483647;")
    w("\t\t\tfiles = (")
    for i, _, c in bfs:
        w(f"\t\t\t\t{i} /* {c} */,")
    w("\t\t\t);")
    w("\t\t\trunOnlyForDeploymentPostprocessing = 0;")
    w("\t\t};")
src_phase(APP_SOURCES_PHASE, app_sources_bf)
src_phase(EXT_SOURCES_PHASE, ext_sources_bf)
w("/* End PBXSourcesBuildPhase section */")

# PBXTargetDependency
w("\n/* Begin PBXTargetDependency section */")
w(f"\t\t{APP_DEP} /* PBXTargetDependency */ = {{")
w("\t\t\tisa = PBXTargetDependency;")
w(f"\t\t\ttarget = {EXT_TARGET} /* UpWidgetExtension */;")
w(f"\t\t\ttargetProxy = {APP_DEP_PROXY} /* PBXContainerItemProxy */;")
w("\t\t};")
w("/* End PBXTargetDependency section */")

# XCBuildConfiguration
w("\n/* Begin XCBuildConfiguration section */")

def proj_common():
    return [
        "ALWAYS_SEARCH_USER_PATHS = NO;",
        "CLANG_ENABLE_MODULES = YES;",
        "CLANG_ENABLE_OBJC_ARC = YES;",
        "ENABLE_STRICT_OBJC_MSGSEND = YES;",
        "GCC_NO_COMMON_BLOCKS = YES;",
        "MACOSX_DEPLOYMENT_TARGET = 14.0;",
        "SDKROOT = macosx;",
        "SWIFT_VERSION = 5.0;",
    ]

w(f"\t\t{PROJ_DEBUG} /* Debug */ = {{")
w("\t\t\tisa = XCBuildConfiguration;")
w("\t\t\tbuildSettings = {")
for s in proj_common():
    w(f"\t\t\t\t{s}")
w("\t\t\t\tDEBUG_INFORMATION_FORMAT = dwarf;")
w("\t\t\t\tENABLE_TESTABILITY = YES;")
w("\t\t\t\tGCC_OPTIMIZATION_LEVEL = 0;")
w("\t\t\t\tONLY_ACTIVE_ARCH = YES;")
w("\t\t\t\tSWIFT_ACTIVE_COMPILATION_CONDITIONS = DEBUG;")
w("\t\t\t\tSWIFT_OPTIMIZATION_LEVEL = \"-Onone\";")
w("\t\t\t};")
w("\t\t\tname = Debug;")
w("\t\t};")

w(f"\t\t{PROJ_RELEASE} /* Release */ = {{")
w("\t\t\tisa = XCBuildConfiguration;")
w("\t\t\tbuildSettings = {")
for s in proj_common():
    w(f"\t\t\t\t{s}")
w("\t\t\t\tDEBUG_INFORMATION_FORMAT = \"dwarf-with-dsym\";")
w("\t\t\t\tSWIFT_OPTIMIZATION_LEVEL = \"-O\";")
w("\t\t\t};")
w("\t\t\tname = Release;")
w("\t\t};")

def app_settings(debug):
    s = [
        "ASSETCATALOG_COMPILER_APPICON_NAME = AppIcon;",
        "ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME = AccentColor;",
        "CODE_SIGN_ENTITLEMENTS = UpWidget/UpWidget.entitlements;",
        "CODE_SIGN_STYLE = Automatic;",
        "COMBINE_HIDPI_IMAGES = YES;",
        "CURRENT_PROJECT_VERSION = 1;",
        "DEVELOPMENT_ASSET_PATHS = \"\\\"UpWidget/Preview Content\\\"\";",
        "ENABLE_HARDENED_RUNTIME = YES;",
        "ENABLE_PREVIEWS = YES;",
        "GENERATE_INFOPLIST_FILE = YES;",
        "INFOPLIST_KEY_LSApplicationCategoryType = \"public.app-category.finance\";",
        "INFOPLIST_KEY_NSHumanReadableCopyright = \"\";",
        "LD_RUNPATH_SEARCH_PATHS = (\"$(inherited)\", \"@executable_path/../Frameworks\", );",
        "MARKETING_VERSION = 1.0;",
        "PRODUCT_BUNDLE_IDENTIFIER = net.arjunbaheti.UpWidget;",
        "PRODUCT_NAME = \"$(TARGET_NAME)\";",
        "SWIFT_EMIT_LOC_STRINGS = YES;",
    ]
    return s

w(f"\t\t{APP_DEBUG} /* Debug */ = {{")
w("\t\t\tisa = XCBuildConfiguration;")
w("\t\t\tbuildSettings = {")
for s in app_settings(True):
    w(f"\t\t\t\t{s}")
w("\t\t\t};")
w("\t\t\tname = Debug;")
w("\t\t};")
w(f"\t\t{APP_RELEASE} /* Release */ = {{")
w("\t\t\tisa = XCBuildConfiguration;")
w("\t\t\tbuildSettings = {")
for s in app_settings(False):
    w(f"\t\t\t\t{s}")
w("\t\t\t};")
w("\t\t\tname = Release;")
w("\t\t};")

def ext_settings():
    return [
        "ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME = AccentColor;",
        "ASSETCATALOG_COMPILER_WIDGET_BACKGROUND_COLOR_NAME = WidgetBackground;",
        "CODE_SIGN_ENTITLEMENTS = UpWidgetExtension/UpWidgetExtension.entitlements;",
        "CODE_SIGN_STYLE = Automatic;",
        "CURRENT_PROJECT_VERSION = 1;",
        "ENABLE_HARDENED_RUNTIME = YES;",
        "GENERATE_INFOPLIST_FILE = YES;",
        "INFOPLIST_FILE = UpWidgetExtension/Info.plist;",
        "INFOPLIST_KEY_CFBundleDisplayName = \"Up Widget\";",
        "INFOPLIST_KEY_NSHumanReadableCopyright = \"\";",
        "LD_RUNPATH_SEARCH_PATHS = (\"$(inherited)\", \"@executable_path/../../../../Frameworks\", );",
        "MARKETING_VERSION = 1.0;",
        "PRODUCT_BUNDLE_IDENTIFIER = net.arjunbaheti.UpWidget.UpWidgetExtension;",
        "PRODUCT_NAME = \"$(TARGET_NAME)\";",
        "SKIP_INSTALL = YES;",
        "SWIFT_EMIT_LOC_STRINGS = YES;",
    ]

w(f"\t\t{EXT_DEBUG} /* Debug */ = {{")
w("\t\t\tisa = XCBuildConfiguration;")
w("\t\t\tbuildSettings = {")
for s in ext_settings():
    w(f"\t\t\t\t{s}")
w("\t\t\t};")
w("\t\t\tname = Debug;")
w("\t\t};")
w(f"\t\t{EXT_RELEASE} /* Release */ = {{")
w("\t\t\tisa = XCBuildConfiguration;")
w("\t\t\tbuildSettings = {")
for s in ext_settings():
    w(f"\t\t\t\t{s}")
w("\t\t\t};")
w("\t\t\tname = Release;")
w("\t\t};")
w("/* End XCBuildConfiguration section */")

# XCConfigurationList
w("\n/* Begin XCConfigurationList section */")
def cfg_list(cid, name, debug, release):
    w(f"\t\t{cid} /* Build configuration list for {name} */ = {{")
    w("\t\t\tisa = XCConfigurationList;")
    w("\t\t\tbuildConfigurations = (")
    w(f"\t\t\t\t{debug} /* Debug */,")
    w(f"\t\t\t\t{release} /* Release */,")
    w("\t\t\t);")
    w("\t\t\tdefaultConfigurationIsVisible = 0;")
    w("\t\t\tdefaultConfigurationName = Release;")
    w("\t\t};")
cfg_list(PROJ_CFG_LIST, "PBXProject \"UpWidget\"", PROJ_DEBUG, PROJ_RELEASE)
cfg_list(APP_CFG_LIST, "PBXNativeTarget \"UpWidget\"", APP_DEBUG, APP_RELEASE)
cfg_list(EXT_CFG_LIST, "PBXNativeTarget \"UpWidgetExtension\"", EXT_DEBUG, EXT_RELEASE)
w("/* End XCConfigurationList section */")

w("\t};")
w(f"\trootObject = {PROJECT} /* Project object */;")
w("}")

import os
os.makedirs("UpWidget.xcodeproj", exist_ok=True)
with open("UpWidget.xcodeproj/project.pbxproj", "w") as f:
    f.write("\n".join(L) + "\n")
print("wrote UpWidget.xcodeproj/project.pbxproj")
