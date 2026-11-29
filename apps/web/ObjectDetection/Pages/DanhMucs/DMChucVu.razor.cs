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
    public partial class DMChucVu
    {
        [Inject] private IDMChucVuService DMCVService { set; get; }
        [Inject] private IToastService ToastService { set; get; }

        [Inject] private IPatientApiClient PatientService { set; get; }
     

        IGrid Grid { get; set; }
       
        string MachucVu{ get; set; }
        string TenchucVu { get; set; }
        string TenTat { get; set; }
        string DienQuanLy { get; set; }
     

      

        DM_ChucVu chucVu = new DM_ChucVu();
        List<DM_ChucVu> DM_ChucVus;
        private MetaData MetaData { set; get; } = new MetaData();

       

        [CascadingParameter]
        private Error Error { set; get; }

        protected Confirmation DeleteConfirmation { set; get; }
        private int DeletedId { set; get; }

        bool isShow = false;
        bool isNew = false;
        protected override async Task OnInitializedAsync()
        {
            DM_ChucVus = await DMCVService.GetDMChucVu();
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
            TenchucVu = "";
            TenTat = "";
            isShow = false;
            isNew = false;
        }

        public void OnNewClick()
        {
            TenchucVu = "";
            TenTat = "";
            isNew = true;
        }

        private async Task OnCreate()
        {
            bool result = false;
            if (isNew)
            {
                chucVu = new DM_ChucVu();
                chucVu.TenChucVu = TenchucVu;
                chucVu.TenTat = TenTat;
                chucVu.IsDeleted = false;
                result = await DMCVService.CreateChucVu(chucVu);
            }
            else
            {
                chucVu.TenChucVu = TenchucVu;
                chucVu.TenTat = TenTat;
                chucVu.IsDeleted = false;
                result = await DMCVService.UpdateChucVu(chucVu.ID_ChucVu,chucVu);
            }
            if (result)
            {
                ToastService.ShowSuccess($"Cập nhật chức vụ thành công.");
                DM_ChucVus = await DMCVService.GetDMChucVu();
            }
            else
            {
                ToastService.ShowError("Cập nhật chức vụ không thành công.");
            }
        }

        void OnFocusedRowChanged(GridFocusedRowChangedEventArgs e)
        {
            chucVu = e.DataItem as DM_ChucVu;
            TenchucVu = chucVu.TenChucVu;
            TenTat = chucVu.TenTat;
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
                await DMCVService.DeleteChucVu(chucVu.ID_ChucVu);
                DM_ChucVus = await DMCVService.GetDMChucVu();
            }
        }
               
    }
}
