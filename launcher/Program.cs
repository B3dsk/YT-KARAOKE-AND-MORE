using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Threading.Tasks;
using System.Windows.Forms;

[assembly: AssemblyTitle("Hudba do triedy")]
[assembly: AssemblyCompany("Miloš Krupa · B3D")]
[assembly: AssemblyProduct("Hudba do triedy")]
[assembly: AssemblyDescription("Spúšťač aplikácie Hudba do triedy")]

internal static class Program
{
    [STAThread]
    private static int Main()
    {
        bool check = Environment.GetEnvironmentVariable("B3D_KARAOKE_CHECK_ONLY") == "1";
        Application.EnableVisualStyles();
        using (var form = new Form())
        using (var icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath))
        using (var process = new Process())
        {
            form.Text = "Hudba do triedy";
            form.Icon = icon;
            form.ClientSize = new Size(440, 104);
            form.StartPosition = FormStartPosition.CenterScreen;
            form.FormBorderStyle = FormBorderStyle.FixedDialog;
            form.ControlBox = false;
            form.BackColor = Color.FromArgb(23, 63, 57);
            var label = new Label { Text = "Pripravujem Hudbu do triedy…", ForeColor = Color.White,
                Dock = DockStyle.Fill, Padding = new Padding(16), Font = SystemFonts.MessageBoxFont };
            form.Controls.Add(label);
            form.Controls.Add(new ProgressBar { Dock = DockStyle.Bottom, Style = ProgressBarStyle.Marquee, Height = 6 });

            int result = 1;
            form.Shown += async delegate {
                try
                {
                    if (check) form.Hide();
                    result = await Task.Run(() => Bootstrap(process, text =>
                        form.BeginInvoke(new Action(() => label.Text = text))));
                    if (result != 0) throw new Exception("Príprava programu zlyhala.");
                }
                catch (Exception ex)
                {
                    result = 1;
                    if (!check) MessageBox.Show(form, ex.Message + "\n\nPodrobnosti: " + LogFile,
                        "Hudba do triedy", MessageBoxButtons.OK, MessageBoxIcon.Error);
                }
                finally { form.Close(); }
            };
            Application.Run(form);
            return result;
        }
    }

    private static readonly string LogFile = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "B3D", "YT-Karaoke", "launcher-" + Process.GetCurrentProcess().Id + ".log");

    private static int Bootstrap(Process process, Action<string> status)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(LogFile));
        var system = Environment.GetFolderPath(Environment.SpecialFolder.System);
        var command = "try { & ([ScriptBlock]::Create([Console]::In.ReadToEnd())) } " +
                      "catch { [Console]::Error.WriteLine($_.Exception.Message); exit 1 }";
        process.StartInfo = new ProcessStartInfo {
            FileName = Path.Combine(system, @"WindowsPowerShell\v1.0\powershell.exe"),
            Arguments = "-NoLogo -NoProfile -NonInteractive -Command \"" + command + "\"",
            CreateNoWindow = true, UseShellExecute = false, RedirectStandardInput = true,
            RedirectStandardOutput = true, RedirectStandardError = true
        };
        // Windows PowerShell must discover its own built-in modules when launched from PowerShell 7.
        process.StartInfo.EnvironmentVariables.Remove("PSModulePath");
        using (var log = File.CreateText(LogFile))
        using (var input = Assembly.GetExecutingAssembly().GetManifestResourceStream("start.ps1"))
        using (var source = new StreamReader(input))
        {
            DataReceivedEventHandler write = delegate(object sender, DataReceivedEventArgs line) {
                if (line.Data == null) return;
                lock (log) { log.WriteLine(line.Data); log.Flush(); }
                if (line.Data.StartsWith("Kontrolujem")) status("Kontrolujem aktualizácie…");
                if (line.Data.StartsWith("Prvy start")) status("Prvý štart môže trvať niekoľko minút. Sťahujem potrebné nástroje…");
            };
            process.OutputDataReceived += write;
            process.ErrorDataReceived += write;
            process.Start();
            process.BeginOutputReadLine();
            process.BeginErrorReadLine();
            process.StandardInput.Write(source.ReadToEnd());
            process.StandardInput.Close();
            process.WaitForExit();
            return process.ExitCode;
        }
    }
}
