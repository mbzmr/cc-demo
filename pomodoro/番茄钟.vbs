Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
curDir = fso.GetParentFolderName(WScript.ScriptFullName)
pythonwPath = ""

On Error Resume Next
' Fast path: read from registry
pythonwPath = WshShell.RegRead("HKLM\SOFTWARE\Python\PythonCore\3.13\InstallPath\")
If pythonwPath <> "" Then pythonwPath = pythonwPath & "\pythonw.exe"
If Not fso.FileExists(pythonwPath) Then pythonwPath = ""

' Fallback: common install locations
If pythonwPath = "" Then
    candidates = Array( _
        WshShell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python313\pythonw.exe", _
        WshShell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python312\pythonw.exe", _
        "C:\Python313\pythonw.exe", _
        "C:\Python312\pythonw.exe" _
    )
    For Each c In candidates
        If fso.FileExists(c) Then
            pythonwPath = c
            Exit For
        End If
    Next
End If

' Last resort: try PATH
If pythonwPath = "" Then pythonwPath = "pythonw.exe"

On Error GoTo 0
WshShell.Run """" & pythonwPath & """ """ & curDir & "\pomodoro.py""", 0, False
