#define AppName "Downloader"

[Setup]
AppId={{{#AppId}}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName}
AppPublisher=Jeffrey
SourceDir=..
OutputDir=release
OutputBaseFilename=downloader-setup
SetupIconFile=assets\icon.ico
WizardSmallImageFile=assets\icon.png
WizardSmallImageFileDynamicDark=assets\icon.png
WizardStyle=modern dynamic
UninstallDisplayIcon={app}\downloader.exe
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#AppName}
DisableDirPage=no
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
Compression=lzma2/ultra64
SolidCompression=yes
LZMADictionarySize=262144
LZMAUseSeparateProcess=yes

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "downloader.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#FfmpegBin}\ffmpeg.exe"; DestDir: "{app}\ffmpeg\bin"; Flags: ignoreversion
Source: "{#FfmpegBin}\ffprobe.exe"; DestDir: "{app}\ffmpeg\bin"; Flags: ignoreversion
Source: "{#FfmpegBin}\..\LICENSE"; DestDir: "{app}\ffmpeg"; Flags: ignoreversion skipifsourcedoesntexist

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\downloader.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\downloader.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ffmpeg\bin\ffmpeg.exe"; Parameters: "-version"; StatusMsg: "Preparing FFmpeg..."; Flags: runhidden
Filename: "{app}\ffmpeg\bin\ffprobe.exe"; Parameters: "-version"; StatusMsg: "Preparing FFmpeg..."; Flags: runhidden
Filename: "{app}\downloader.exe"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
