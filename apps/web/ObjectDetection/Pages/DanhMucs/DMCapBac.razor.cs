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
    public partial class DMCapBac
    {
        [Inject] private IDMCapBacService DMCBService { set; get; }
        [Inject] private IToastService ToastService { set; get; }

        [Inject] private IPatientApiClient PatientService { set; get; }
     

        IGrid Grid { get; set; }
       
        string MaQuanHam{ get; set; }
        string TenQuanHam { get; set; }
        string TenTat { get; set; }
        string DienQuanLy { get; set; }
     

      

        Dm_QuanHam quanHam = new Dm_QuanHam();
        List<Dm_QuanHam> dm_QuanHams;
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
            dm_QuanHams = await DMCBService.GetDMCapBac();
            isNew = true;
        }



        public void ChooseUpDate(tbl_DangKyVaoTham dataupdate)
        {
            //dangKyVaoTham = dataupdate;
            //SelectedLoaiGiayTo = Data.Find(x => x.id_Loai == dangKyVaoTham.LoaiGiayTo);
            //SoGiayTo = dangKyVaoTham.SoGiayTo;
            //HoTen = dangKyVaoTham.HoTen;
            //NamSinh = dangKyVaoTham.NamSinh != null ? dangKyVaoTham.NamSinh : 0;
            //DiaChi = dangKyVaoTham.DiaChi;
            //SoDienThoai = dangKyVaoTham.SoDienThoai;
            //KhoaPhong = KhoaPhongs.ToList().Find(k => k.ID_PhongBan == dangKyVaoTham.ID_KhoaPhong);
            //benhnhan = BenhNhans.ToList().Find(bn => bn.MaBenhNhan == dangKyVaoTham.MaBenhNhan);
            //NgayTham = dangKyVaoTham.NgayTham;
            //SoThe = dangKyVaoTham.SoThe != null ? dangKyVaoTham.SoThe.ToString() : "";
            //isShow = true;
            //isNew = false;
        }

        public void OnCancel()
        {
            isShow = false;
            isNew = false;
        }

        public void OnNewClick()
        {
            MaQuanHam = "";
            TenQuanHam = "";
            TenTat = "";
            DienQuanLy = "";
            isNew = true;
        }

        private async Task OnCreate()
        {
            bool result = false;
            if (isNew)
            {
                quanHam = new Dm_QuanHam();
                quanHam.MaQuanHam = Convert.ToInt32(MaQuanHam);
                quanHam.TenQuanHam = TenQuanHam;
                quanHam.TenTat = TenTat;
                quanHam.DienQuanLy = DienQuanLy;
                quanHam.IsDeleted = false;
                result = await DMCBService.CreateCapBac(quanHam);
            }
            else
            {
                quanHam.MaQuanHam = Convert.ToInt32(MaQuanHam);
                quanHam.TenQuanHam = TenQuanHam;
                quanHam.TenTat = TenTat;
                quanHam.DienQuanLy = DienQuanLy;
                quanHam.IsDeleted = false;
                result = await DMCBService.UpdateCapBac(quanHam.ID,quanHam);
            }
            if (result)
            {
                ToastService.ShowSuccess($"Cập nhật cấp bậc thành công.");
                dm_QuanHams = await DMCBService.GetDMCapBac();
            }
            else
            {
                ToastService.ShowError("Cập nhật cấp bậc không thành công.");
            }
        }

        void OnFocusedRowChanged(GridFocusedRowChangedEventArgs e)
        {
            quanHam = e.DataItem as Dm_QuanHam;
            MaQuanHam = quanHam.MaQuanHam.ToString();
            TenQuanHam = quanHam.TenQuanHam;
            TenTat = quanHam.TenTat;
            DienQuanLy = quanHam.DienQuanLy ;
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
                await DMCBService.DeleteCapBac(quanHam.ID);
                dm_QuanHams = await DMCBService.GetDMCapBac();
            }
        }
               
    }
}
