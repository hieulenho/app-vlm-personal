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
    public partial class DMKhoaPhong
    {
        [Inject] private IDMKhoaPhongService DMKPService { set; get; }
        [Inject] private IToastService ToastService { set; get; }

        IGrid Grid { get; set; }
       
        string MaKhoaPhong{ get; set; }
        string TenPhongBan { get; set; }
        string TenTat { get; set; }
     

        DM_PhongBan phongBan = new DM_PhongBan();
        List<DM_PhongBan> DM_PhongBans;
        private MetaData MetaData { set; get; } = new MetaData();

        [CascadingParameter]
        private Error Error { set; get; }

        protected Confirmation DeleteConfirmation { set; get; }
        private int DeletedId { set; get; }

        bool isShow = false;
        bool isNew = false;
        protected override async Task OnInitializedAsync()
        {
            DM_PhongBans = await DMKPService.GetDMKhoaPhong();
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
            MaKhoaPhong = "";
            TenPhongBan = "";
            TenTat = "";
            isNew = true;
        }

        private async Task OnCreate()
        {
            bool result = false;
            if (isNew)
            {
                phongBan = new DM_PhongBan();
                phongBan.MaKhoaPhong = MaKhoaPhong;
                phongBan.TenPhongBan = TenPhongBan;
                phongBan.TenTat = TenTat;
                phongBan.isDeleted = false;
                result = await DMKPService.CreateKhoaPHong(phongBan);
            }
            else
            {
                phongBan.MaKhoaPhong = MaKhoaPhong;
                phongBan.TenPhongBan = TenPhongBan;
                phongBan.TenTat = TenTat;
                phongBan.isDeleted = false;
                result = await DMKPService.UpdateKhoaPhong(phongBan.ID_PhongBan,phongBan);
            }
            if (result)
            {
                ToastService.ShowSuccess($"Cập nhật khoa phòng thành công.");
                DM_PhongBans = await DMKPService.GetDMKhoaPhong();
            }
            else
            {
                ToastService.ShowError("Cập nhật khoa phòng không thành công.");
            }
        }

        void OnFocusedRowChanged(GridFocusedRowChangedEventArgs e)
        {
            phongBan = e.DataItem as DM_PhongBan;
            MaKhoaPhong = phongBan.MaKhoaPhong.ToString();
            TenPhongBan = phongBan.TenPhongBan;
            TenTat = phongBan.TenTat;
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
                await DMKPService.DeleteKhoaPhong(phongBan.ID_PhongBan);
                DM_PhongBans = await DMKPService.GetDMKhoaPhong();
            }
        }
               
    }
}
