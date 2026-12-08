; Bo cai dat CAD2GIS - bien dich bang Inno Setup 6:  packaging\build.bat
#define AppName "CAD2GIS"
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#define Src ".."
; QGIS 3.x LTR (Qt5/PyQt5). KHONG dung QGIS 4.x: ban 4 chuyen sang Qt6, khong co PyQt5.
#define QgisVer "3.44.16"
#ifdef TESTDL
  ; Ban thu: tai mot file nho thay cho QGIS va khong chay msiexec
  #define QgisUrl "https://download.osgeo.org/osgeo4w/v2/osgeo4w-setup.exe"
#else
  #define QgisUrl "https://download.qgis.org/downloads/QGIS-OSGeo4W-" + QgisVer + "-1.msi"
#endif
#define OdaPage "https://www.opendesign.com/guestfiles/oda_file_converter"

[Setup]
AppId={{6C7B3E1A-2F4D-4C8B-9E1A-CAD2615A0001}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=CAD2GIS
AppComments=Chuyển bản vẽ DWG/DXF địa hình sang MapInfo TAB và MicroStation DGN
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
; Cai cho nguoi dung hien tai, khong can quyen quan tri (de luu duoc bo quy tac)
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
OutputDir={#Src}\dist
OutputBaseFilename=CAD2GIS_Setup_{#AppVersion}
SetupIconFile={#Src}\app\icon.ico
UninstallDisplayIcon={app}\app\icon.ico
UninstallDisplayName={#AppName} {#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ShowLanguageDialog=no

[Languages]
Name: "vi"; MessagesFile: "compiler:Default.isl"

[Messages]
SetupAppTitle=Cài đặt
SetupWindowTitle=Cài đặt %1
ButtonBack=< &Quay lại
ButtonNext=&Tiếp >
ButtonInstall=&Cài đặt
ButtonOK=Đồng ý
ButtonCancel=Hủy
ButtonYes=&Có
ButtonNo=&Không
ButtonFinish=&Hoàn tất
ButtonBrowse=&Chọn...
ButtonWizardBrowse=C&họn...
ExitSetupTitle=Thoát cài đặt
ExitSetupMessage=Cài đặt chưa xong. Nếu thoát bây giờ, chương trình sẽ không được cài.%n%nBạn có muốn thoát?
WelcomeLabel1=Chào mừng đến với trình cài đặt [name]
WelcomeLabel2=Chương trình sẽ cài [name/ver] lên máy tính.%n%n[name] chuyển bản vẽ địa hình DWG/DXF sang MapInfo TAB và MicroStation DGN V7 (VN-2000, chữ tiếng Việt TCVN3/Unicode).%n%nCAD2GIS cần QGIS 3.x LTR và ODA File Converter (đều miễn phí). Nếu máy còn thiếu, trình cài sẽ tải và cài QGIS tự động (cần Internet) và hướng dẫn cài ODA.
WizardSelectDir=Chọn thư mục cài đặt
SelectDirDesc=Cài [name] vào đâu?
SelectDirLabel3=[name] sẽ được cài vào thư mục sau.
SelectDirBrowseLabel=Bấm Tiếp để tiếp tục. Muốn chọn thư mục khác thì bấm Chọn.
WizardSelectTasks=Chọn thêm tùy chọn
SelectTasksDesc=Bạn muốn tạo thêm những gì?
SelectTasksLabel2=Chọn các tùy chọn rồi bấm Tiếp.
WizardReady=Sẵn sàng cài đặt
ReadyLabel1=Đã sẵn sàng cài [name].
ReadyLabel2a=Bấm Cài đặt để bắt đầu, hoặc Quay lại để xem lại.
ReadyLabel2b=Bấm Cài đặt để bắt đầu.
WizardInstalling=Đang cài đặt
InstallingLabel=Vui lòng chờ trong khi [name] được cài lên máy.
FinishedHeadingLabel=Hoàn tất cài đặt [name]
FinishedLabelNoIcons=Đã cài xong [name].
FinishedLabel=Đã cài xong [name]. Mở chương trình bằng biểu tượng trên Desktop hoặc Start Menu.
ClickFinish=Bấm Hoàn tất để đóng trình cài đặt.
ConfirmUninstall=Bạn có chắc muốn gỡ %1? (Các file kết quả đã chuyển đổi không bị xóa.)
UninstalledAll=Đã gỡ %1 khỏi máy.
PrivilegesRequiredOverrideTitle=Chọn kiểu cài đặt
PrivilegesRequiredOverrideInstruction=Cài cho ai?
PrivilegesRequiredOverrideText1=%1 có thể cài cho mọi người dùng (cần quyền quản trị) hoặc chỉ cho bạn.
PrivilegesRequiredOverrideText2=%1 có thể cài chỉ cho bạn hoặc cho mọi người dùng (cần quyền quản trị).
PrivilegesRequiredOverrideAllUsers=Cài cho &mọi người dùng
PrivilegesRequiredOverrideAllUsersRecommended=Cài cho &mọi người dùng (khuyên dùng)
PrivilegesRequiredOverrideCurrentUser=Chỉ cài cho &tôi
PrivilegesRequiredOverrideCurrentUserRecommended=Chỉ cài cho &tôi (khuyên dùng)

[CustomMessages]
TaskDesktop=Tạo biểu tượng trên &Desktop
TaskSendTo=Thêm vào menu chuột phải "Send to" (gửi file DWG sang CAD2GIS)
TaskGroup=Lối tắt:
RunApp=Mở CAD2GIS ngay
TaskPrereq=Phần mềm cần thiết còn thiếu trên máy (cần Internet):
TaskQgis=Tải và cài QGIS {#QgisVer} LTR (bắt buộc; tải ~560 MB, cần ~3 GB ổ đĩa, 5–10 phút)
TaskOda=Cài ODA File Converter (để đọc file DWG; trình cài sẽ mở trang tải chính thức)

[Tasks]
Name: "installqgis"; Description: "{cm:TaskQgis}"; GroupDescription: "{cm:TaskPrereq}"; Check: not QgisFound
Name: "installoda"; Description: "{cm:TaskOda}"; GroupDescription: "{cm:TaskPrereq}"; Check: not OdaFound
Name: "desktopicon"; Description: "{cm:TaskDesktop}"; GroupDescription: "{cm:TaskGroup}"
Name: "sendto"; Description: "{cm:TaskSendTo}"; GroupDescription: "{cm:TaskGroup}"

[Files]
Source: "{#Src}\app\*.py"; DestDir: "{app}\app"; Flags: ignoreversion
Source: "{#Src}\app\icon.png"; DestDir: "{app}\app"; Flags: ignoreversion
Source: "{#Src}\app\icon.ico"; DestDir: "{app}\app"; Flags: ignoreversion
; Bo quy tac: khong ghi de neu nguoi dung da sua (khi cai ban moi de len)
Source: "{#Src}\rules\*.json"; DestDir: "{app}\rules"; Flags: onlyifdoesntexist
Source: "{#Src}\sample\mau_dia_hinh.dxf"; DestDir: "{app}\sample"; Flags: ignoreversion
Source: "{#Src}\tools\*.py"; DestDir: "{app}\tools"; Flags: ignoreversion
Source: "{#Src}\CAD2GIS.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Src}\CAD2GIS.vbs"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Src}\cad2gis_cli.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Src}\qgis_env.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Src}\README.md"; DestDir: "{app}"; DestName: "HuongDan.txt"; Flags: ignoreversion isreadme

[Icons]
Name: "{group}\CAD2GIS"; Filename: "{sys}\wscript.exe"; Parameters: """{app}\CAD2GIS.vbs"""; WorkingDir: "{app}"; IconFilename: "{app}\app\icon.ico"; Comment: "Chuyển DWG/DXF sang MapInfo / MicroStation"
Name: "{group}\Hướng dẫn CAD2GIS"; Filename: "{app}\HuongDan.txt"
Name: "{group}\Gỡ CAD2GIS"; Filename: "{uninstallexe}"
Name: "{autodesktop}\CAD2GIS"; Filename: "{sys}\wscript.exe"; Parameters: """{app}\CAD2GIS.vbs"""; WorkingDir: "{app}"; IconFilename: "{app}\app\icon.ico"; Tasks: desktopicon
Name: "{usersendto}\CAD2GIS"; Filename: "{sys}\wscript.exe"; Parameters: """{app}\CAD2GIS.vbs"""; WorkingDir: "{app}"; IconFilename: "{app}\app\icon.ico"; Tasks: sendto

[Run]
Filename: "{sys}\wscript.exe"; Parameters: """{app}\CAD2GIS.vbs"""; WorkingDir: "{app}"; Description: "{cm:RunApp}"; Flags: postinstall nowait skipifsilent; Check: QgisFound

[UninstallDelete]
Type: filesandordirs; Name: "{app}\app\__pycache__"
Type: filesandordirs; Name: "{app}\tools\__pycache__"

[Code]
function DirMatches(const Pattern, Marker: String): Boolean;
var
  R: TFindRec;
  Base: String;
begin
  Result := False;
  Base := ExtractFilePath(Pattern);
  if FindFirst(Pattern, R) then
  try
    repeat
      if (R.Attributes and FILE_ATTRIBUTE_DIRECTORY <> 0) and
         FileExists(Base + R.Name + Marker) then
      begin
        Result := True;
        Exit;
      end;
    until not FindNext(R);
  finally
    FindClose(R);
  end;
end;

{ QGIS hop le = QGIS 3.x co PyQt5 (QGIS 4.x dung Qt6 nen khong dung duoc) }
function OsgeoHasPyQt5(const Root: String): Boolean;
begin
  Result := FileExists(Root + '\bin\o4w_env.bat') and
            DirMatches(Root + '\apps\Python3*', '\Lib\site-packages\PyQt5\__init__.py');
end;

function QgisFound: Boolean;
var
  R: TFindRec;
  Base: String;
begin
#ifdef TESTDL
  Result := False;
  Exit;
#endif
  Result := OsgeoHasPyQt5('C:\OSGeo4W') or OsgeoHasPyQt5('C:\OSGeo4W64');
  if Result then Exit;
  Base := ExpandConstant('{commonpf64}\');
  if FindFirst(Base + 'QGIS*', R) then
  try
    repeat
      if (R.Attributes and FILE_ATTRIBUTE_DIRECTORY <> 0) and OsgeoHasPyQt5(Base + R.Name) then
      begin
        Result := True;
        Exit;
      end;
    until not FindNext(R);
  finally
    FindClose(R);
  end;
end;

function OdaFound: Boolean;
begin
  Result := DirMatches(ExpandConstant('{commonpf64}\ODA\*'), '\ODAFileConverter.exe') or
            DirMatches(ExpandConstant('{commonpf32}\ODA\*'), '\ODAFileConverter.exe');
end;

{ ---- Tai va cai QGIS LTR ---- }
function OnDownloadProgress(const Url, FileName: String; const Progress, ProgressMax: Int64): Boolean;
begin
  if ProgressMax > 0 then
  begin
    WizardForm.ProgressGauge.Max := 1000;
    WizardForm.ProgressGauge.Position := Integer((Progress * 1000) div ProgressMax);
    WizardForm.StatusLabel.Caption := Format('Đang tải QGIS {#QgisVer}: %d / %d MB', [
      Integer(Progress div 1048576), Integer(ProgressMax div 1048576)]);
  end;
  Result := True;
end;

procedure InstallQgis;
var
  Msi: String;
  Code: Integer;
  Ok: Boolean;
begin
  WizardForm.StatusLabel.Caption := 'Đang kết nối tới qgis.org...';
  Log('Tai QGIS: {#QgisUrl}');
  try
    DownloadTemporaryFile('{#QgisUrl}', 'QGIS-LTR.msi', '', @OnDownloadProgress);
  except
    Log('Loi tai QGIS: ' + GetExceptionMessage);
    SuppressibleMsgBox('Không tải được QGIS:' + #13#10 + GetExceptionMessage + #13#10#13#10 +
      'Hãy kiểm tra Internet rồi chạy lại bộ cài, hoặc tự tải QGIS {#QgisVer} LTR tại qgis.org.' + #13#10 +
      'CAD2GIS vẫn được cài nhưng chỉ chạy được khi máy có QGIS 3.x.',
      mbError, MB_OK, IDOK);
    Exit;
  end;
  Msi := ExpandConstant('{tmp}\QGIS-LTR.msi');
  Log('Da tai xong QGIS: ' + Msi);
#ifdef TESTDL
  Log('TESTDL: bo qua buoc chay msiexec');
  Exit;
#endif
  WizardForm.StatusLabel.Caption :=
    'Đang cài QGIS {#QgisVer} LTR (5–10 phút). Windows sẽ hỏi quyền quản trị, hãy bấm Yes.';
  WizardForm.ProgressGauge.Style := npbstMarquee;
  try
    Ok := Exec(ExpandConstant('{sys}\msiexec.exe'), '/i "' + Msi + '" /passive /norestart',
               '', SW_SHOW, ewWaitUntilTerminated, Code);
  finally
    WizardForm.ProgressGauge.Style := npbstNormal;
  end;
  Log(Format('msiexec QGIS: ok=%d ma=%d', [Ord(Ok), Code]));
  if not Ok or ((Code <> 0) and (Code <> 3010)) then
    SuppressibleMsgBox(Format('Cài QGIS không thành công (mã %d).', [Code]) + #13#10 +
      'Nếu bạn đã bấm No ở hộp thoại quyền quản trị, hãy chạy lại bộ cài.' + #13#10 +
      'Có thể tự cài QGIS {#QgisVer} LTR tại qgis.org.', mbError, MB_OK, IDOK)
  else if Code = 3010 then
    SuppressibleMsgBox('QGIS đã cài xong. Hãy khởi động lại máy trước khi dùng CAD2GIS.',
      mbInformation, MB_OK, IDOK);
end;

{ ---- ODA: trang tai chan tai tu dong, nen huong dan nguoi dung tai bang trinh duyet ---- }
procedure GuideOda;
var
  Err: Integer;
begin
  if OdaFound then Exit;
  if WizardSilent then
  begin
    Log('ODA: che do im lang, bo qua');
    Exit;
  end;
  MsgBox('Trình duyệt sẽ mở trang tải ODA File Converter (miễn phí).' + #13#10#13#10 +
    '1. Bấm Download ở dòng "Windows 10 or later (x64)".' + #13#10 +
    '2. Mở file .msi vừa tải và cài với thư mục mặc định.' + #13#10 +
    '3. Quay lại đây và bấm OK.', mbInformation, MB_OK);
  ShellExec('open', '{#OdaPage}', '', '', SW_SHOWNORMAL, ewNoWait, Err);
  while not OdaFound do
    if MsgBox('Chưa thấy ODA File Converter trên máy.' + #13#10#13#10 +
         'Cài xong thì bấm OK để kiểm tra lại.' + #13#10 +
         'Bấm Cancel để bỏ qua (cài sau cũng được; khi đó CAD2GIS chỉ đọc được DXF).',
         mbConfirmation, MB_OKCANCEL) = IDCANCEL then
      Exit;
  MsgBox('Đã nhận ODA File Converter. CAD2GIS đọc được mọi phiên bản DWG.', mbInformation, MB_OK);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssInstall) and WizardIsTaskSelected('installqgis') then
    InstallQgis;
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('installoda') then
    GuideOda;
end;
