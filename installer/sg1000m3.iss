; Build through scripts/build-installer.ps1. Payload paths are an explicit allowlist.
#ifndef ReleaseDir
  #error ReleaseDir is required
#endif
#ifndef AppVersion
  #error AppVersion is required
#endif
#ifndef NumericVersion
  #error NumericVersion is required
#endif
#ifndef OutputDir
  #error OutputDir is required
#endif
#ifndef OutputBaseName
  #error OutputBaseName is required
#endif
#ifndef SignEnabled
  #error SignEnabled must be 0 or 1
#endif
#if (SignEnabled != "0") && (SignEnabled != "1")
  #error SignEnabled must be 0 or 1
#endif
#if SignEnabled == "1"
  #ifndef StageDir
    #error StageDir is required for signed uninstallers
  #endif
#endif

[Setup]
AppId={{BEA7D2A6-9B19-40C9-A810-B9928FD77B4E}
AppName=SG-1000M3emu
AppVersion={#AppVersion}
AppPublisher=fukuyori
VersionInfoVersion={#NumericVersion}
DefaultDirName={autopf}\SG-1000M3emu
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\sg1000m3.exe
OutputDir={#OutputDir}
OutputBaseFilename={#OutputBaseName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
#if SignEnabled == "1"
SignTool=certsign
SignedUninstaller=yes
SignedUninstallerDir={#StageDir}
#else
SignedUninstaller=no
#endif

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "japanese"; MessagesFile: "compiler:Languages\Japanese.isl"

[Files]
Source: "{#ReleaseDir}\sg1000m3.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#ReleaseDir}\SDL3.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#ReleaseDir}\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#ReleaseDir}\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#ReleaseDir}\docs\emu\sega\README.md"; DestDir: "{app}\docs\emu\sega"; Flags: ignoreversion
Source: "{#ReleaseDir}\docs\emu\sega\README.ja.md"; DestDir: "{app}\docs\emu\sega"; Flags: ignoreversion
Source: "{#ReleaseDir}\docs\emu\z80\README.md"; DestDir: "{app}\docs\emu\z80"; Flags: ignoreversion
Source: "{#ReleaseDir}\docs\emu\z80\README.ja.md"; DestDir: "{app}\docs\emu\z80"; Flags: ignoreversion
Source: "{#ReleaseDir}\licenses\emu2413.txt"; DestDir: "{app}\licenses"; Flags: ignoreversion
Source: "{#ReleaseDir}\licenses\sigma-MIT.txt"; DestDir: "{app}\licenses"; Flags: ignoreversion
Source: "{#ReleaseDir}\licenses\sigma-THIRD_PARTY_NOTICES.md"; DestDir: "{app}\licenses"; Flags: ignoreversion
Source: "{#ReleaseDir}\licenses\SDL3.txt"; DestDir: "{app}\licenses"; Flags: ignoreversion
