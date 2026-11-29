using Blazored.LocalStorage;
using Blazored.Toast;
using Microsoft.AspNetCore.Components.Authorization;
using Microsoft.AspNetCore.Components.Web;
using Microsoft.AspNetCore.Components.WebAssembly.Hosting;
using ObjectDetection.Services;
//using DevExpress.Blazor;
//using DevExpress.Blazor.Configuration;
using MudBlazor.Services;
using ObjectDetection;
using Blazorise;
using Blazorise.Bootstrap5;
using Blazorise.Icons.FontAwesome;
using Blazorise.RichTextEdit;

namespace ObjectDetection
{
    public class Program
    {
        public static async Task Main(string[] args)
        {
            var builder = WebAssemblyHostBuilder.CreateDefault(args);
            builder.RootComponents.Add<App>("#app");
            builder.RootComponents.Add<HeadOutlet>("head::after");
            builder.Services.AddBlazoredToast();
           
            builder.Services.AddTransient<PageAuthorizationClient, PageAuthorizationClient>();
            builder.Services.AddBlazoredLocalStorage();
            builder.Services.AddAuthorizationCore();
            builder.Services.AddScoped<AuthenticationStateProvider, ApiAuthenticationStateProvider>();
           
            builder.Services.AddScoped<IDoiTuongService, DoiTuongService>();

            builder.Services.AddScoped(sp => {
                var dotNetUrl = builder.Configuration["DotNetApiUrl"];
                if (string.IsNullOrWhiteSpace(dotNetUrl))
                {
                    dotNetUrl = builder.Configuration["BackendApiUrl"] ?? builder.HostEnvironment.BaseAddress;
                }
                if (dotNetUrl.StartsWith("/"))
                {
                    dotNetUrl = builder.HostEnvironment.BaseAddress.TrimEnd('/') + dotNetUrl;
                }
                if (!dotNetUrl.EndsWith("/"))
                {
                    dotNetUrl += "/";
                }
                return new HttpClient { BaseAddress = new Uri(dotNetUrl) };
            });
            //builder.Services.AddDevExpressBlazor(options =>
            //{
            //    options.BootstrapVersion = BootstrapVersion.v5;
            //    options.SizeMode = SizeMode.Small;
            //});
            builder.Services.AddMudServices();
            builder.Services
             .AddBlazorise(options =>
             {
                 options.Immediate = true;
             })
             .AddBootstrap5Providers()
             .AddFontAwesomeIcons()
             .AddBlazoriseRichTextEdit();//

            //builder.Services.AddBlazoriseRichTextEdit();
            await builder.Build().RunAsync();
        }
    }
}
