using Blazored.Toast.Services;
using DevExpress.Blazor;
using Microsoft.AspNetCore.Components;
using ObjectDetection.Api.Models;
using ObjectDetection.Models;
using ObjectDetection.Models.SeedWork;
using ObjectDetection.Components;
using ObjectDetection.Layout;
using ObjectDetection.Services;

namespace ObjectDetection.Pages.DanhMucs
{
    public partial class DMDanToc
    {
        [Inject] private IDMDanTocService DMCBService { set; get; }
        [Inject] private IToastService ToastService { set; get; }

        [Inject] private IPatientApiClient PatientService { set; get; }


        IGrid Grid { get; set; }

        string MaDanToc { get; set; }
        string TenDanToc { get; set; }
    




        DM_DanToc danToc = new DM_DanToc();
        List<DM_DanToc> dm_DanTocs;
        private MetaData MetaData { set; get; } = new MetaData();

        private DangKyVaoThamSearch dangKyVaoThamSearch = new DangKyVaoThamSearch();

        [CascadingParameter]
        private Error Error { set; get; }

        protected Confirmation DeleteConfirmation { set; get; }
        private int DeletedId { set; get; }

        bool isShow = false;
        bool isNew = false;
        protected override async Task OnInitializedAsync()
        {
            dm_DanTocs = await DMCBService.GetDMDanToc();
            isNew = true;
        }



    
        public void OnCancel()
        {
            isShow = false;
            isNew = false;
        }

        public void OnNewClick()
        {
            MaDanToc = string.Empty;
            TenDanToc = string.Empty;
            isNew = true;
        }

        private async Task OnCreate()
        {
            bool result = false;
            if (isNew)
            {
                danToc = new DM_DanToc();
                danToc.MaDanToc = MaDanToc;
                danToc.TenDanToc = TenDanToc;
                danToc.IsDeleted = false;
                result = await DMCBService.CreateDanToc(danToc);
            }
            else
            {
                danToc.MaDanToc = MaDanToc;
                danToc.TenDanToc = TenDanToc;
                danToc.IsDeleted = false;
                result = await DMCBService.UpdateDanToc(danToc.ID_DanToc, danToc);
            }
            if (result)
            {
                ToastService.ShowSuccess($"Cập nhật dân tộc thành công.");
                dm_DanTocs = await DMCBService.GetDMDanToc();
            }
            else
            {
                ToastService.ShowError("Cập nhật dân tộc không thành công.");
            }
        }

        void OnFocusedRowChanged(GridFocusedRowChangedEventArgs e)
        {
            danToc = e.DataItem as DM_DanToc;
            MaDanToc = danToc.MaDanToc;
            TenDanToc = danToc.TenDanToc;
            isNew = false;
        }

        public void OnDelete()
        {
            //deleted_DKVT = deleted;
            DeleteConfirmation.Show();
        }
        public async Task OnConfirmDelete(bool deleteConfirmed)
        {
            if (deleteConfirmed)
            {
                await DMCBService.DeleteDanToc(danToc.ID_DanToc);
                dm_DanTocs = await DMCBService.GetDMDanToc();
            }
        }

    }
}
