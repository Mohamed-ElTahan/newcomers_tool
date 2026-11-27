[Setup]
AppName=منظومة ادخال السجلات
AppVersion=1.0
DefaultDirName={autopf}\منظومة ادخال السجلات
DefaultGroupName=منظومة ادخال السجلات
OutputDir=installer_output
OutputBaseFilename=منظومة_ادخال_السجلات_Setup
SetupIconFile=M:\millitary\newcomers_tool\icon.ico
Compression=lzma
SolidCompression=yes

[Files]
Source: "M:\millitary\newcomers_tool\output\main\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\منظومة ادخال السجلات"; Filename: "{app}\main.exe"; IconFilename: "{app}\icon.ico"
Name: "{autodesktop}\منظومة ادخال السجلات"; Filename: "{app}\main.exe"; IconFilename: "{app}\icon.ico"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "إنشاء اختصار على سطح المكتب"; GroupDescription: "خيارات إضافية:"; Flags: unchecked