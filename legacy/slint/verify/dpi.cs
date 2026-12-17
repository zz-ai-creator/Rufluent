using System;
using System.Runtime.InteropServices;
using System.Drawing;
public class VmDpi {
 [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr h,out Rectangle r);
 [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr h,IntPtr dc,uint flags);
 [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr v);
 [DllImport("user32.dll")] static extern bool PostMessage(IntPtr h,int msg,int key,int xy);
 [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h,IntPtr after,int x,int y,int w,int height,uint flags);
 [DllImport("user32.dll")] static extern int GetSystemMetrics(int id);
 [DllImport("user32.dll")] static extern bool ClientToScreen(IntPtr h,ref Point p);
 [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h,out Rectangle r);
 [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] static extern int GetWindowLongW(IntPtr h,int key);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowTextW(IntPtr h,System.Text.StringBuilder buffer,int capacity);
 public static string Title(IntPtr h){
  var buffer=new System.Text.StringBuilder(2048);
  GetWindowTextW(h,buffer,buffer.Capacity);
  return buffer.ToString();
 }
 delegate bool WindowVisitor(IntPtr h,IntPtr data);
 [DllImport("user32.dll")] static extern bool EnumWindows(WindowVisitor visit,IntPtr data);
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
 [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
 public static IntPtr Fixture(int pid,string prefix){
  IntPtr found=IntPtr.Zero;
  EnumWindows((h,data)=>{
   GetWindowThreadProcessId(h,out var owner);
   if(owner!=(uint)pid || !IsWindowVisible(h) || !Title(h).StartsWith(prefix,StringComparison.Ordinal))return true;
   found=h;
   return false;
  },IntPtr.Zero);
  return found;
 }
 static void KeepBehind(IntPtr h){
  if(Environment.GetEnvironmentVariable("RUFLUENT_BACKGROUND_TEST")!="1")return;
  // GWL_EXSTYLE must contain WS_EX_NOACTIVATE and exclude WS_EX_TOPMOST.
  if((GetWindowLongW(h,-20)&0x08000008)!=0x08000000)throw new Exception("Unexpected validation window style");
  if(GetForegroundWindow()==h)throw new Exception("Validation window unexpectedly activated");
  // HWND_BOTTOM, SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE.
  if(!SetWindowPos(h,new IntPtr(1),0,0,0,0,0x13))throw new Exception("Cannot lower validation window");
 }
 static void Position(IntPtr h,int x,int y){
  var p=new Point(0,0);
  GetWindowRect(h,out var r);
  ClientToScreen(h,ref p);
  SetWindowPos(h,IntPtr.Zero,r.X-p.X-x,r.Y-p.Y-y,0,0,0x15);
  PostMessage(h,0x200,0,0x00040004);
 }
 public static void AvoidHover(IntPtr h){
  var ctx=SetThreadDpiAwarenessContext(new IntPtr(-4));
  try{Position(h,0,0);}finally{SetThreadDpiAwarenessContext(ctx);}
  // Send a local move to the empty window margin without moving the desktop pointer.
  PostMessage(h,0x200,0,0x00040004);
 }
 public static string Save(IntPtr h,string path,bool gallery){return Save(h,path,gallery,false);}
 public static string Save(IntPtr h,string path,bool gallery,bool popup){return Save(h,path,gallery,popup,false);}
 public static string Save(IntPtr h,string path,bool gallery,bool popup,bool preserveHover){
  var ctx=SetThreadDpiAwarenessContext(new IntPtr(-4));
  try{
   Rectangle r;
   if(!GetClientRect(h,out r) || r.Width<16 || r.Height<16)return "pending";
   KeepBehind(h);
   using(var b=new Bitmap(r.Width,r.Height,System.Drawing.Imaging.PixelFormat.Format24bppRgb)){
    // Skia software can clip PrintWindow to the monitor. Collect the
    // visible client rectangles at 1:1 with no resizing or desktop pixels.
    int sw=GetSystemMetrics(0)-24,sh=GetSystemMetrics(1)-24;
    using(var g=Graphics.FromImage(b))
    using(var tile=new Bitmap(r.Width,r.Height,System.Drawing.Imaging.PixelFormat.Format24bppRgb)){
     for(int y=0;y<r.Height;y+=sh)for(int x=0;x<r.Width;x+=sw){
      int dx=Math.Min(x,Math.Max(0,r.Width-sw)),dy=Math.Min(y,Math.Max(0,r.Height-sh));
      if(!preserveHover)Position(h,dx,dy);
      System.Threading.Thread.Sleep(75);
      using(var surface=Graphics.FromImage(tile)){
       var dc=surface.GetHdc();try{if(!PrintWindow(h,dc,3))throw new Exception("No client image");}finally{surface.ReleaseHdc(dc);}
      }
      var part=new Rectangle(x,y,Math.Min(r.Width-x,sw),Math.Min(r.Height-y,sh));
      g.SetClip(part);
      g.DrawImageUnscaled(tile,0,0);
      g.ResetClip();
     }
    }
    // Ignore the first blank frame, never capture the desktop.
    if(!popup && b.GetPixel(gallery?r.Width/10:r.Width/4,gallery?r.Height*3/10:r.Height/30)==b.GetPixel(0,0))return "pending";
    if(gallery && b.GetPixel(r.Width-8,r.Height-8)!=b.GetPixel(8,8))return "pending";
    b.Save(path,System.Drawing.Imaging.ImageFormat.Png);
    return r.Size.ToString()+" "+b.GetPixel(0,0).ToString();
   }
  }finally{SetThreadDpiAwarenessContext(ctx);}
 }
}
