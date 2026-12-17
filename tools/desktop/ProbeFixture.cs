// Independent UIA client calibration only. This is not the application under test.
using System;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Threading;

class ProbeFixture {
    [STAThread]
    static void Main(string[] args) {
        var stack = new StackPanel();
        var window = new Window {
            Title = "Performance", Width = 320, Height = 550,
            Content = stack, ShowActivated = false, ShowInTaskbar = false
        };
        var edit = new TextBox { Height = 24 };
        AutomationProperties.SetName(edit, args.Length > 0 ? "Other" : "Search");
        stack.Children.Add(edit);
        bool alternate = false;
        for (int i=1; i<=17; i++) {
            var button = new Button { Content = "Row " + i.ToString("D3"), Height=24 };
            button.Click += delegate {
                alternate = !alternate;
                for (int j=1; j<=17; ++j)
                    ((Button)stack.Children[j]).Content = (alternate ? "Item " : "Row ") + j.ToString("D3");
            };
            stack.Children.Add(button);
        }
        var timer = new DispatcherTimer { Interval = TimeSpan.FromSeconds(35) };
        timer.Tick += delegate { window.Close(); };
        timer.Start();
        new Application().Run(window);
    }
}
