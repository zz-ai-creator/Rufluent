if (!('StateInput' -as [type])) {
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class StateInput {
 [DllImport("user32.dll")] static extern bool PostMessage(IntPtr w,int msg,int key,int xy);
 [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr v);
 [DllImport("user32.dll")] static extern bool GetCursorPos(out System.Drawing.Point p);
 [DllImport("user32.dll")] static extern bool ClientToScreen(IntPtr w,ref System.Drawing.Point p);
 [DllImport("user32.dll")] static extern bool SetCursorPos(int x,int y);
 static System.Drawing.Point saved,last;
 static bool moved;
 public static void Move(IntPtr w,int x,int y){
  var old=SetThreadDpiAwarenessContext(new IntPtr(-4));
  try{
   GetCursorPos(out var pos);
   if(!moved) saved=pos;
   if(moved && (Math.Abs(pos.X-last.X)>2 || Math.Abs(pos.Y-last.Y)>2))throw new Exception("Pointer moved. Test stopped.");
   var pt=new System.Drawing.Point(x,y);
   ClientToScreen(w,ref pt);
   SetCursorPos(pt.X,pt.Y);GetCursorPos(out last);moved=true;
  }finally{SetThreadDpiAwarenessContext(old);}
 }
 public static void Restore(){
  var old=SetThreadDpiAwarenessContext(new IntPtr(-4));
  GetCursorPos(out var pos);
  if(moved && pos==last)SetCursorPos(saved.X,saved.Y);
  moved=false;SetThreadDpiAwarenessContext(old);
 }
 public static void Send(IntPtr w,int msg,int key,int data){
  var old=SetThreadDpiAwarenessContext(new IntPtr(-4));
  try{PostMessage(w,msg,key,data);}finally{SetThreadDpiAwarenessContext(old);}
 }
}
"@
}
function Send-Pointer($msg,$x,$y,$pressed=0){
    if(!$FocusOnly -and $msg -eq 512){[StateInput]::Move($h,$x,$y)}
    [StateInput]::Send($h,$msg,$pressed,($y -shl 16) -bor $x)
}
function Assert-Color($name,$x,$y,$rgb){
    $t=[Diagnostics.Stopwatch]::StartNew()
    do{
        if([VmPixel]::Seen($h,$rgb,$x,$y)){return}
        Start-Sleep -Milliseconds 15
    }while($t.ElapsedMilliseconds -lt 1300)
    throw "$name at $x,$y sample $([VmPixel]::Sample.ToString('X6')) expected $($rgb.ToString('X6'))"
}
