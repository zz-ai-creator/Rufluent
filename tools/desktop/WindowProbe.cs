// Compile with the .NET Framework UI Automation client. No global input hooks.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Automation;
using System.Web.Script.Serialization;

// Native UIA and the managed UIA client deliver notifications through different paths.
// Reserved members preserve the Windows SDK interface order and are never called.
[ComImport, Guid("30CBE57D-D9D0-452A-AB13-7AC5AC4825EE"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IFocusClient {
    void ReservedCompareElements();
    void ReservedCompareRuntimeIds();
    void ReservedGetRootElement();
    void ReservedElementFromHandle();
    void ReservedElementFromPoint();
    IFocusSource GetFocusedElement();
    void ReservedGetRootElementBuildCache();
    void ReservedElementFromHandleBuildCache();
    void ReservedElementFromPointBuildCache();
    void ReservedGetFocusedElementBuildCache();
    void ReservedCreateTreeWalker();
    void ReservedControlViewWalker();
    void ReservedContentViewWalker();
    void ReservedRawViewWalker();
    void ReservedRawViewCondition();
    void ReservedControlViewCondition();
    void ReservedContentViewCondition();
    void ReservedCreateCacheRequest();
    void ReservedCreateTrueCondition();
    void ReservedCreateFalseCondition();
    void ReservedCreatePropertyCondition();
    void ReservedCreatePropertyConditionEx();
    void ReservedCreateAndCondition();
    void ReservedCreateAndConditionFromArray();
    void ReservedCreateAndConditionFromNativeArray();
    void ReservedCreateOrCondition();
    void ReservedCreateOrConditionFromArray();
    void ReservedCreateOrConditionFromNativeArray();
    void ReservedCreateNotCondition();
    void ReservedAddAutomationEventHandler();
    void ReservedRemoveAutomationEventHandler();
    void ReservedAddPropertyChangedEventHandlerNativeArray();
    void ReservedAddPropertyChangedEventHandler();
    void ReservedRemovePropertyChangedEventHandler();
    void ReservedAddStructureChangedEventHandler();
    void ReservedRemoveStructureChangedEventHandler();
    void AddFocusChangedEventHandler(IntPtr cache, IFocusListener listener);
    void RemoveFocusChangedEventHandler(IFocusListener listener);
}

[ComImport, Guid("D22108AA-8AC5-49A5-837B-37BBB3D7591E"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IFocusSource {
    void ReservedSetFocus();
    void ReservedGetRuntimeId();
    void ReservedFindFirst();
    void ReservedFindAll();
    void ReservedFindFirstBuildCache();
    void ReservedFindAllBuildCache();
    void ReservedBuildUpdatedCache();
    void ReservedGetCurrentPropertyValue();
    void ReservedGetCurrentPropertyValueEx();
    void ReservedGetCachedPropertyValue();
    void ReservedGetCachedPropertyValueEx();
    void ReservedGetCurrentPatternAs();
    void ReservedGetCachedPatternAs();
    void ReservedGetCurrentPattern();
    void ReservedGetCachedPattern();
    void ReservedGetCachedParent();
    void ReservedGetCachedChildren();
    int CurrentProcessId();
    void ReservedCurrentControlType();
    void ReservedCurrentLocalizedControlType();
    [return:MarshalAs(UnmanagedType.BStr)] string CurrentName();
}

[ComVisible(true), Guid("C270F6B5-5C69-4290-9745-7A7F97169468"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IFocusListener {
    void HandleFocusChangedEvent(IFocusSource sender);
}

[ComVisible(true), ClassInterface(ClassInterfaceType.None)]
public sealed class NativeFocus : IFocusListener {
    public int Received, Matched, LookupErrors;
    public int ProcessId;
    public readonly List<string> Events = new List<string>();
    public void HandleFocusChangedEvent(IFocusSource sender) {
        Interlocked.Increment(ref Received);
        try {
            if (ProcessId<=0 || sender==null || sender.CurrentProcessId()!=ProcessId) return;
            string name = sender.CurrentName();
            Interlocked.Increment(ref Matched);
            if (name=="Search" || name=="Row 001" || name=="Item 001") {
                lock (Events) Events.Add(name);
            }
        } catch (COMException) { Interlocked.Increment(ref LookupErrors); }
    }
}

class WindowProbe {
    static NativeFocus native = new NativeFocus();
    static IFocusClient client;
    static bool NativeFocused(string expected) {
        var focused = client.GetFocusedElement();
        return focused!=null && focused.CurrentProcessId()==pid && focused.CurrentName()==expected;
    }
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);
    [DllImport("user32.dll")] static extern bool PostMessageW(IntPtr hwnd, uint message, IntPtr wParam, IntPtr lParam);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern uint MapVirtualKeyW(uint code, uint mode);
    delegate bool Visit(IntPtr handle, IntPtr unused);
    [DllImport("user32.dll")] static extern bool EnumWindows(Visit callback, IntPtr unused);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr hwnd, System.Text.StringBuilder title, int size);
    static IntPtr WindowFor(int processId) {
        using (var process = Process.GetProcessById(processId)) {
            var timer = Stopwatch.StartNew();
            while (!process.HasExited && timer.ElapsedMilliseconds < 6000) {
                var handles = new List<IntPtr>();
                EnumWindows(delegate(IntPtr handle, IntPtr unused) {
                    uint owner;
                    GetWindowThreadProcessId(handle,out owner);
                    if (owner == processId && IsWindowVisible(handle)) {
                        var title = new System.Text.StringBuilder(128);
                        GetWindowText(handle,title,128);
                        if (title.ToString()=="Performance") handles.Add(handle);
                    }
                    return true;
                },IntPtr.Zero);
                if (handles.Count>1) throw new InvalidOperationException("Ambiguous Performance window");
                if (handles.Count==1) return handles[0];
                Thread.Sleep(80);
            }
            throw new InvalidOperationException("No visible Performance window");
        }
    }
    static IntPtr window;
    static int pid;
    static AutomationElement root;
    static readonly Dictionary<string,object> results = new Dictionary<string,object>();
    static readonly List<string> errors = new List<string>();
    static readonly List<string> notifications = new List<string>();

    static void Guard() {
        uint current;
        if (window == IntPtr.Zero || GetWindowThreadProcessId(window, out current) == 0 || current != pid)
            throw new InvalidOperationException("Target window changed");
    }
    static void Check(string name, bool pass) {
        results[name] = pass;
        if (!pass) errors.Add(name);
    }
    static bool Wait(Func<bool> condition) {
        var timer = Stopwatch.StartNew();
        do {
            Guard();
            try { if (condition()) return true; } catch (ElementNotAvailableException) {}
            Thread.Sleep(40);
        } while (timer.ElapsedMilliseconds < 2200);
        return false;
    }
    static AutomationElement Find(string name, ControlType type) {
        Guard();
        var element = root.FindFirst(TreeScope.Descendants, new AndCondition(
            new PropertyCondition(AutomationElement.NameProperty, name),
            new PropertyCondition(AutomationElement.ControlTypeProperty, type)));
        if (element != null && element.Current.ProcessId != pid)
            throw new InvalidOperationException("Foreign automation provider");
        return element;
    }
    static int holdMs = 80;
    static void Key(int code) {
        var scan = (int)MapVirtualKeyW((uint)code, 0) << 16;
        Guard();
        if (!PostMessageW(window, 0x100, (IntPtr)code, (IntPtr)(scan | 1)))
            throw new InvalidOperationException("Window rejected key down");
        if (holdMs>0) Thread.Sleep(holdMs);
        Guard();
        if (!PostMessageW(window, 0x101, (IntPtr)code, (IntPtr)(scan | unchecked((int)0xc0000001))))
            throw new InvalidOperationException("Window rejected key up");
    }
    static bool Focused(string name, ControlType type) {
        var control = Find(name,type);
        return control != null && control.Current.HasKeyboardFocus;
    }
    static string Value() {
        var edit = Find("Search",ControlType.Edit);
        object pattern;
        if (edit == null || !edit.TryGetCurrentPattern(ValuePattern.Pattern, out pattern)) return null;
        return ((ValuePattern)pattern).Current.Value;
    }
    static bool Rows(string prefix) {
        var all = root.FindAll(TreeScope.Descendants, new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Button));
        var names = new HashSet<string>();
        foreach (AutomationElement item in all) {
            if (item.Current.ProcessId != pid) return false;
            names.Add(item.Current.Name);
        }
        int oldCount=0,newCount=0;
        foreach(string name in names) {
            if (name.StartsWith("Row ")) oldCount++;
            if (name.StartsWith("Item ")) newCount++;
        }
        results["countsFor"+prefix] = new int[]{oldCount,newCount};
        if (names.Count < 17) return false;
        for (int i=1; i<=17; ++i) if (!names.Contains(prefix + " " + i.ToString("D3"))) return false;
        return true;
    }
    static int managedReceived, beforePid, otherProcess, unavailable, matchedProcess, cacheErrors;
    static void FocusChanged(object source, AutomationFocusChangedEventArgs e) {
        Interlocked.Increment(ref managedReceived);
        try {
            var element = (AutomationElement)source;
            if (pid<=0) { Interlocked.Increment(ref beforePid); return; }
            if (element.Cached.ProcessId != pid) { Interlocked.Increment(ref otherProcess); return; }
            var name = element.Cached.Name;
            var type = element.Cached.ControlType.ProgrammaticName;
            Interlocked.Increment(ref matchedProcess);
            lock (notifications) notifications.Add("focusRole:"+type);
            if (name!="Search" && name!="Row 001" && name!="Item 001") return;
            lock (notifications) notifications.Add("focus:"+name);
        } catch (ElementNotAvailableException) { Interlocked.Increment(ref unavailable); }
        catch (InvalidOperationException) { Interlocked.Increment(ref cacheErrors); }
        catch (COMException) { Interlocked.Increment(ref cacheErrors); }
    }
    static bool HasFocusEvent(string label) {
        lock (notifications) return notifications.Contains("focus:"+label);
    }
    static bool FocusEvents() {
        lock (notifications) return notifications.Contains("focus:Search") && notifications.Contains("focus:Row 001");
    }
    static void Observe(object source, AutomationPropertyChangedEventArgs e) {
        if (e.Property == AutomationElement.HasKeyboardFocusProperty && true.Equals(e.NewValue)) {
            try {
                var element = (AutomationElement)source;
                if (element.Current.ProcessId == pid) {
                    var name = element.Current.Name;
                    if (name=="Search" || name=="Row 001") lock (notifications) notifications.Add("focusProperty:"+name);
                }
            } catch (ElementNotAvailableException) {}
        }
        lock (notifications) {
            if (notifications.Count < 512) notifications.Add(e.Property.ProgrammaticName);
        }
    }
    static void Subscribe() {
        client = (IFocusClient)Activator.CreateInstance(Type.GetTypeFromCLSID(new Guid("FF48DBA4-60EF-4201-AA87-54103EEF594E")));
        client.AddFocusChangedEventHandler(IntPtr.Zero,native);
        var cache = new CacheRequest();
        cache.Add(AutomationElement.ProcessIdProperty);
        cache.Add(AutomationElement.NameProperty);
        cache.Add(AutomationElement.ControlTypeProperty);
        using (cache.Activate()) Automation.AddAutomationFocusChangedEventHandler(FocusChanged);
    }
    static void Run(bool interact) {
        Guard();
        if (interact && client == null) Subscribe();
        native.ProcessId = pid;
        root = AutomationElement.FromHandle(window);
        if (root.Current.ProcessId != pid || root.Current.Name != "Performance")
            throw new InvalidOperationException("Expected Performance window in selected process");
        Check("windowRole",root.Current.ControlType == ControlType.Window);
        Check("searchEdit",Wait(()=>Find("Search",ControlType.Edit) != null));
        Check("rowButtons",Wait(()=>Rows("Row")));
        var controls = root.FindAll(TreeScope.Descendants,Condition.TrueCondition);
        var counts = new Dictionary<string,int>();
        foreach (AutomationElement element in controls) {
            string role = element.Current.ControlType.ProgrammaticName;
            if (!counts.ContainsKey(role)) counts[role] = 0;
            counts[role]++;
        }
        results["roles"] = counts;
        Check("emptyValue",Value() == "");
        if (!interact || errors.Count != 0) return;
        var editor = Find("Search",ControlType.Edit);
        var button = Find("Row 001",ControlType.Button);
        Check("keyboardFocusable",editor.Current.IsKeyboardFocusable && button.Current.IsKeyboardFocusable);
        Automation.AddAutomationPropertyChangedEventHandler(root,TreeScope.Descendants,Observe,
            AutomationElement.HasKeyboardFocusProperty,ValuePattern.ValueProperty,AutomationElement.NameProperty);
        Guard();
        editor.SetFocus();
        Check("editFocus",Wait(()=>Focused("Search",ControlType.Edit)));
        if (!(bool)results["editFocus"]) return;
        if (!Focused("Search",ControlType.Edit)) throw new InvalidOperationException("Search lost focus");
        results["nativeEditorFocus"] = NativeFocused("Search");
        results["foregroundAtInput"] = GetForegroundWindow()==window;
        Key(0x37);
        Check("keyboardValue",Wait(()=>Value()=="7"));
        var entered = Value();
        results["valueLength"] = entered == null ? -1 : entered.Length;
        if ((bool)results["keyboardValue"]) {
            Key(8);
            Check("backspace",Wait(()=>Value()==""));
        }
        if (!Focused("Search",ControlType.Edit)) throw new InvalidOperationException("Search lost focus after input");
        Key(9);
        Check("tabToFirst",Wait(()=>Focused("Row 001",ControlType.Button)));
        if (!(bool)results["tabToFirst"]) return;
        if (!Focused("Row 001",ControlType.Button)) throw new InvalidOperationException("First row lost focus");
        results["nativeRowFocus"] = NativeFocused("Row 001");
        Key(32);
        Check("spaceUpdatesRows",Wait(()=>Rows("Item")));
        Check("stableFocus",Wait(()=>Focused("Item 001",ControlType.Button)));
        var item = Find("Item 001",ControlType.Button);
        object invoke;
        if (item!=null && item.TryGetCurrentPattern(InvokePattern.Pattern,out invoke)) {
            Guard();
            ((InvokePattern)invoke).Invoke();
            Check("invokeRestoresRows",Wait(()=>Rows("Row")));
        } else Check("invokeRestoresRows",false);
        Check("editRetained",Value()=="");
        Check("focusNotification",Wait(FocusEvents));
        Check("editorFocusEvent",HasFocusEvent("Search"));
        lock (native.Events) {
            Check("nativeEditorEvent",native.Events.Contains("Search"));
            Check("nativeTabEvent",native.Events.Contains("Row 001"));
        }
        Check("valueNotification",Wait(()=>Notified(ValuePattern.ValueProperty)));
        Check("nameNotification",Wait(()=>Notified(AutomationElement.NameProperty)));
    }
    static bool Notified(AutomationProperty property) {
        lock (notifications) return notifications.Contains(property.ProgrammaticName);
    }
    [MTAThread]
    static int Main(string[] args) {
        try {
            if (args[0]=="listen") {
                Subscribe();
                Console.WriteLine("ready");
                Console.Out.Flush();
                pid = int.Parse(Console.ReadLine());
                native.ProcessId = pid;
            } else pid = int.Parse(args[0]);
            window = WindowFor(pid);
            if (args[1]=="immediate") holdMs=0;
            results["keyHoldMs"]=holdMs;
            Run(args[1]!="inspect" && args[1]!="wrong-name");
        } catch (Exception e) { errors.Add(e.GetType().Name + ": " + e.Message); }
        finally {
            if (client!=null) {
                results["nativeCallbacks"] = native.Received;
                results["nativeMatched"] = native.Matched;
                results["lookupErrors"] = native.LookupErrors;
                try { client.RemoveFocusChangedEventHandler(native); }
                catch (COMException) { errors.Add("Native focus handler cleanup"); }
                lock (native.Events) results["nativeFocusEvents"] = native.Events.ToArray();
            }
            Automation.RemoveAllEventHandlers();
            if (client != null) {
                results["managedCallbacks"] = managedReceived;
                results["managedRouting"] = new { beforePid, otherProcess, unavailable, matchedProcess, cacheErrors };
            }
        }
        lock (notifications) {
            Console.WriteLine(new JavaScriptSerializer().Serialize(new {
                results,errors,notifications,ime="unverified",screenReader="unverified"
            }));
        }
        return errors.Count==0 ? 0 : 1;
    }
}
