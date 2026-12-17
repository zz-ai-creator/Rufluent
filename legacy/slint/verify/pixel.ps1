if (!('VmPixel' -as [type])) {
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class VmPixel {
 [DllImport("user32.dll")] static extern IntPtr GetDC(IntPtr w);
 [DllImport("user32.dll")] static extern int ReleaseDC(IntPtr w,IntPtr dc);
 [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr w,IntPtr dc,uint flags);
 [DllImport("gdi32.dll")] static extern IntPtr CreateCompatibleDC(IntPtr dc);
 [DllImport("gdi32.dll")] static extern IntPtr CreateCompatibleBitmap(IntPtr dc,int width,int height);
 [DllImport("gdi32.dll")] static extern IntPtr SelectObject(IntPtr dc,IntPtr obj);
 [DllImport("gdi32.dll")] static extern bool DeleteObject(IntPtr obj);
 [DllImport("gdi32.dll")] static extern bool DeleteDC(IntPtr dc);
 [DllImport("gdi32.dll")] static extern uint GetPixel(IntPtr dc,int x,int y);
 [DllImport("user32.dll")] static extern bool PostMessage(IntPtr w,int m,int b,int xy);
 [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr after,int x,int y,int w,int height,int flags);
 [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr v);
 public static uint Sample;
 public static bool Seen(IntPtr w,int rgb){return Seen(w,rgb,24,24);}
 public static bool Seen(IntPtr w,int rgb,int x,int y){
  var old=SetThreadDpiAwarenessContext(new IntPtr(-4));
  try {
  if(x<0 || y<0)return false;
  var screen=GetDC(IntPtr.Zero);
  if(screen==IntPtr.Zero)return false;
  var dc=CreateCompatibleDC(screen);
  var bmp=CreateCompatibleBitmap(screen,x+1,y+1);
  ReleaseDC(IntPtr.Zero,screen);
  var previous=IntPtr.Zero;
  try {
   if(dc==IntPtr.Zero || bmp==IntPtr.Zero)return false;
   previous=SelectObject(dc,bmp);
   if(previous==IntPtr.Zero || !PrintWindow(w,dc,3))return false;
   uint c=GetPixel(dc,x,y);
   if(c==uint.MaxValue)return false;
   Sample=((c&255)<<16)|(c&65280)|(c>>16);
   return Math.Abs((int)(c&255)-(rgb>>16))<=3 && Math.Abs((int)((c>>8)&255)-((rgb>>8)&255))<=3 && Math.Abs((int)(c>>16)-(rgb&255))<=3;
  } finally {
   if(previous!=IntPtr.Zero)SelectObject(dc,previous);
   if(bmp!=IntPtr.Zero)DeleteObject(bmp);
   if(dc!=IntPtr.Zero)DeleteDC(dc);
  }
  } finally { SetThreadDpiAwarenessContext(old); }
 }
 public static void Click(IntPtr w){Click(w,24,24);}
 public static void Click(IntPtr w,int x,int y){
  var old=SetThreadDpiAwarenessContext(new IntPtr(-4));
  int xy=(y<<16)|x;
  PostMessage(w,512,0,xy);
  PostMessage(w,513,1,xy);
  PostMessage(w,514,0,xy);
  SetThreadDpiAwarenessContext(old);
 }
}
"@
}
function Wait-ProbePixel($proc,$rgb) {
    $t=[Diagnostics.Stopwatch]::StartNew()
    do {
        $proc.Refresh()
        if($proc.HasExited){throw 'Probe exited'}
        $h=$proc.MainWindowHandle
        if($h -and $proc.MainWindowTitle -eq "Rufluent Probe"){[void][VmPixel]::SetWindowPos($h,[IntPtr]1,0,0,0,0,0x13)}
        if($h -and [VmPixel]::Seen($h,$rgb)){return}
        Start-Sleep -Milliseconds 10
    } while ($t.ElapsedMilliseconds -lt 4000)
    throw 'Pixel timeout. Check client capture, backend and probe files.'
}
