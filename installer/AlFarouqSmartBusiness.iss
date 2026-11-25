#define MyAppName "Al-Farouq Smart Business"
#define MyAppVersion "0.1.0"
[Setup]
AppId={7C25D5C0-7D33-4F19-AF60-123456789ABC}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\Al-Farouq Smart Business
DefaultGroupName={#MyAppName}
OutputDir=output
OutputBaseFilename=AlFarouqSmartBusiness_Setup
Compression=lzma
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64
[Files]
Source: "..\dist\AlFarouqSmartBusiness\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
[Icons]
Name: "{autoprograms}\Al-Farouq Smart Business"; Filename: "{app}\AlFarouqSmartBusiness.exe"
Name: "{autodesktop}\Al-Farouq Smart Business"; Filename: "{app}\AlFarouqSmartBusiness.exe"
[Run]
Filename: "{app}\AlFarouqSmartBusiness.exe"; Description: "تشغيل البرنامج"; Flags: postinstall nowait
