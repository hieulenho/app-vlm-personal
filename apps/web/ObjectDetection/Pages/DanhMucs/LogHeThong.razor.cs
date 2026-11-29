using Blazored.Toast.Configuration;
using Blazored.Toast.Services;
using DevExpress.Blazor;
using Microsoft.AspNetCore.Components;
using ObjectDetection.Api.Models;
using ObjectDetection.Models;
using ObjectDetection.Models.SeedWork;
using System.ServiceModel.Channels;
using ObjectDetection.Components;
using ObjectDetection.Services;
using ObjectDetection.Layout;
using DevExpress.Pdf.Native.BouncyCastle.Asn1.X509;

namespace ObjectDetection.Pages.DanhMucs
{
    public partial class LogHeThong
    {
        [Inject] private ILogHeThongService LHTService { set; get; }
        [Inject] private IToastService ToastService { set; get; }

        IGrid Grid { get; set; }
        
        List<Log_HeThong> listLog;
        
        protected override async Task OnInitializedAsync()
        {
            listLog = await LHTService.GetLogHeThong();
        }

       
               
    }
}
