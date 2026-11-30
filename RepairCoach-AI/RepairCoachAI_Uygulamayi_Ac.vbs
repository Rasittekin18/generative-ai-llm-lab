Set WshShell = CreateObject("WScript.Shell")
Set FSO = CreateObject("Scripting.FileSystemObject")

ProjectDir = FSO.GetParentFolderName(WScript.ScriptFullName)
LocalAppData = WshShell.ExpandEnvironmentStrings("%LOCALAPPDATA%")
PythonW = LocalAppData & "\RepairCoachAI\venv\Scripts\pythonw.exe"
Launcher = ProjectDir & "\launcher.pyw"

If Not FSO.FileExists(PythonW) Then
    MsgBox "Sanal ortam bulunamadi: " & PythonW & vbCrLf & "Lutfen once README.md icindeki kurulumu calistirin.", 16, "RepairCoachAI"
    WScript.Quit 1
End If

WshShell.Run """" & PythonW & """ """ & Launcher & """", 0, False
