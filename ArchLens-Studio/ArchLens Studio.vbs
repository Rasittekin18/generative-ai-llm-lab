Set objShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")
strDir = objFSO.GetParentFolderName(WScript.ScriptFullName)
strPythonW = strDir & "\backend\.venv\Scripts\pythonw.exe"
strLauncher = strDir & "\launcher.py"

If Not objFSO.FileExists(strPythonW) Then
    MsgBox "Python virtual environment not found at: " & strPythonW, 16, "ArchLens Studio"
    WScript.Quit 1
End If

objShell.CurrentDirectory = strDir
objShell.Run Chr(34) & strPythonW & Chr(34) & " " & Chr(34) & strLauncher & Chr(34), 0, False
