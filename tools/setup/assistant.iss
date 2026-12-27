; The setup file for people who have no Python: Python and all libraries are inside. tools\installer.py builds it, and says there what SOURCE, OUT, VERSION, NUMBERS and PYTHON are.
#define Name "Voice Assistant for Claude Code"

[Setup]
AppId={{6E0B7C52-3B0D-4E57-9C1E-6A4C7D8F2B19}
AppName={#Name}
AppVersion={#VERSION}
AppVerName={#Name} {#VERSION}
VersionInfoVersion={#NUMBERS}
VersionInfoDescription={#Name}
; For you alone, in your own user folder: no question for an administrator, and never in OneDrive
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\friday-voice
UsePreviousAppDir=yes
DisableDirPage=yes
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
MinVersion=10.0.19041
; Windows would offer to close the programs that use our files, and with them your terminals. PrepareToInstall looks for itself.
CloseApplications=no
WizardStyle=modern dynamic
SetupIconFile={#SOURCE}\friday\ui\friday.ico
UninstallDisplayIcon={app}\friday\ui\friday.ico
LicenseFile={#SOURCE}\LICENSE
OutputDir={#OUT}
OutputBaseFilename=voice-assistant-setup
Compression=lzma2/max
SolidCompression=yes
LZMAUseSeparateProcess=yes
LZMANumBlockThreads=4

[Files]
Source: "{#SOURCE}\*"; DestDir: "{app}"; Excludes: "\python"; Flags: recursesubdirs createallsubdirs
Source: "{#SOURCE}\python\*"; DestDir: "{app}\python"; Check: NeedsPython; Flags: recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\{#Name} - set up"; Filename: "{cmd}"; Parameters: "{code:SetUp}"; WorkingDir: "{app}"; IconFilename: "{app}\friday\ui\friday.ico"

[Run]
; Python makes these by itself, too, but then the first start and the first answers are slow
Filename: "{app}\venv\Scripts\python.exe"; Parameters: "-I -X utf8 -m compileall -q -j 0 ""{app}\friday"" ""{app}\venv\Lib\site-packages"""; StatusMsg: "Making the first start quick..."; Flags: runhidden
Filename: "{cmd}"; Parameters: "{code:SetUp}"; WorkingDir: "{app}"; Description: "Give it a name and teach it your voice (5 minutes, in a quiet room)"; Flags: postinstall nowait skipifsilent

[UninstallRun]
; Out of Claude Code, the Start menu and the start with Windows. A copy in another folder is left alone, see upkeep.uninstall.
Filename: "{app}\venv\Scripts\python.exe"; Parameters: "-I -X utf8 ""{app}\friday\run.py"" command uninstall"; WorkingDir: "{app}"; RunOnceId: "TakeOut"; Flags: runhidden

[UninstallDelete]
; Made while it ran. Your voice and settings are in %USERPROFILE%\.friday-voice, and stay.
Type: filesandordirs; Name: "{app}\venv"
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\friday"
Type: filesandordirs; Name: "{app}\.update"
Type: filesandordirs; Name: "{app}\before-*"

[Messages]
FinishedLabelNoIcons=[name] is on your computer. Claude Code has to be there, too, signed in with a claude.ai account.
FinishedLabel=[name] is on your computer. Claude Code has to be there, too, signed in with a claude.ai account.
ConfirmUninstall=Remove %1? Terminals that are open in the app should be ended first. Your voice, names and settings stay in the folder .friday-voice in your user folder.

[Code]
const
  // What this program brought. Anything else in the folder is not touched.
  Ours = 'friday,docs,tests,tools,models,licenses,requirements.txt,install.cmd,README.md,CHANGELOG.md,CLAUDE.md,LICENSE,';
var
  Before: String;          // where the version of before waits until the new one is complete
  KeepPython, Done: Boolean;

function Part(const Words: String): String;
begin
  Result := '"' + ExpandConstant('{app}\venv\Scripts\python.exe') + '" -I -X utf8 "' + ExpandConstant('{app}\friday\run.py') + '" command ' + Words;
end;

function SetUp(Param: String): String;
begin   // off first: another copy may still be listening
  Result := '/d /s /c "' + Part('off') + ' & ' + Part('setup') + ' & pause"';
end;

function NeedsPython: Boolean;
begin
  Result := not KeepPython;
end;

// Windows lets nobody write to a program that runs. That a folder can be moved says nothing: it can, also with a running program in it.
function Runs(const Folder: String): Boolean;
var
  Names: TArrayOfString;
  Each, Tries: Integer;
  Opened: TFileStream;
begin
  Names := ['python.exe', 'pythonw.exe'];
  for Tries := 1 to 12 do begin   // the hook of Claude Code runs for a moment now and then
    Result := False;
    for Each := 0 to GetArrayLength(Names) - 1 do
      if FileExists(Folder + '\' + Names[Each]) then
        try
          Opened := TFileStream.Create(Folder + '\' + Names[Each], fmOpenReadWrite or fmShareDenyNone);
          Opened.Free;
        except
          Result := True;
        end;
    if not Result then
      exit;
    Sleep(250);
  end;
end;

// All of a folder, one by one when it cannot be moved as a whole
function Move(const Source, Target: String): Boolean;
var
  Found: TFindRec;
begin
  Result := RenameFile(Source, Target);
  if Result or not DirExists(Source) then
    exit;
  Result := ForceDirectories(Target);
  if Result and FindFirst(Source + '\*', Found) then
    try
      repeat
        if (Found.Name <> '.') and (Found.Name <> '..') then
          Result := Move(Source + '\' + Found.Name, Target + '\' + Found.Name) and Result;
      until not FindNext(Found);
    finally
      FindClose(Found);
    end;
  RemoveDir(Source);
end;

procedure PutBack;
var
  Place: String;
  Found: TFindRec;
begin
  Place := ExpandConstant('{app}');
  if FindFirst(Before + '\*', Found) then
    try
      repeat
        if (Found.Name <> '.') and (Found.Name <> '..') then begin
          if DirExists(Place + '\' + Found.Name) then
            DelTree(Place + '\' + Found.Name, True, True, True)
          else
            DeleteFile(Place + '\' + Found.Name);
          if not Move(Before + '\' + Found.Name, Place + '\' + Found.Name) then
            Log('Could not put back ' + Found.Name);
        end;
      until not FindNext(Found);
    finally
      FindClose(Found);
    end;
  RemoveDir(Before);
  Before := '';
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Place, Old, Rest, Name: String;
  Code: Integer;
begin
  Place := ExpandConstant('{app}');
  if DirExists(Place + '\.git') then begin
    Result := 'The copy in ' + Place + ' was made with Git, so it is updated with Git.';
    exit;
  end;
  if FileExists(Place + '\.update\swapping') then begin
    Result := 'An update is being finished. Press Back and try again in a minute.';
    exit;
  end;
  KeepPython := False;
  if not DirExists(Place + '\venv') then
    exit;
  if FileExists(Place + '\friday\run.py') then
    Exec(Place + '\venv\Scripts\python.exe', '-I -X utf8 "' + Place + '\friday\run.py" command off', Place, SW_HIDE, ewWaitUntilTerminated, Code);
  if Runs(Place + '\venv\Scripts') then begin
    Result := 'The app or a window of Claude Code still uses the version before. Close them, then press Back and try again. Terminals in the app go on.';
    exit;
  end;
  if Runs(Place + '\python') then begin   // a terminal of the app is open: its Python stays where it is
    KeepPython := GetVersionNumbersString(Place + '\python\python314.dll', Old) and (Old = '{#GetVersionNumbersString(SOURCE + "\python\python314.dll")}');
    if not KeepPython then begin
      Result := 'This version brings a newer Python, and terminals of the app are still open. End them first (the × beside each name), then press Back and try again.';
      exit;
    end;
  end;
  Before := Place + '\before-' + GetDateTimeString('yyyymmddhhnnss', #0, #0);
  if not ForceDirectories(Before) then
    Result := 'The folder ' + Place + ' cannot be written to.';
  Rest := 'venv,' + Ours;
  if not KeepPython then
    Rest := 'python,' + Rest;
  while (Result = '') and (Rest <> '') do begin
    Name := Copy(Rest, 1, Pos(',', Rest) - 1);
    Delete(Rest, 1, Pos(',', Rest));
    if (DirExists(Place + '\' + Name) or FileExists(Place + '\' + Name)) and not Move(Place + '\' + Name, Before + '\' + Name) then
      Result := 'Another program is using ' + Name + ' in ' + Place + '. Close it, then press Back and try again.';
  end;
  if Result <> '' then
    PutBack;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Lines: TArrayOfString;
begin
  if CurStep = ssPostInstall then begin
    SetArrayLength(Lines, 3);   // where the libraries find their Python
    Lines[0] := 'home = ' + ExpandConstant('{app}\python');
    Lines[1] := 'include-system-site-packages = false';
    Lines[2] := 'version = {#PYTHON}';
    if not SaveStringsToUTF8FileWithoutBOM(ExpandConstant('{app}\venv\pyvenv.cfg'), Lines, False) then
      RaiseException('The folder of the program cannot be written to.');
    Done := True;
  end;
end;

procedure DeinitializeSetup;
begin
  if Before = '' then
    exit;
  if Done then
    DelTree(Before, True, True, True)   // what an open terminal still runs stays there until the program is removed
  else
    PutBack;
end;
