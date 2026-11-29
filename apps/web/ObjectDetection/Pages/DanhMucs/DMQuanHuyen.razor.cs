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
using System.Drawing;

namespace ObjectDetection.Pages.DanhMucs
{
    public partial class DMQuanHuyen
    {
        [Inject] private IDMQuanHuyenService DMQHService { set; get; }
        [Inject] private IDMTinhThanhService DMTTService { set; get; }
        [Inject] private IToastService ToastService { set; get; }

        IGrid Grid { get; set; }
       
        string MaQuanHuyen{ get; set; }
        string TenQuanHuyen { get; set; }
        string TenTat { get; set; }
     

        DM_QuanHuyen quanHuyen = new DM_QuanHuyen();
        DM_TinhThanh tinhThanh = new DM_TinhThanh();
        List<DM_QuanHuyen> DM_QuanHuyens;
        List<DM_TinhThanh> DM_TinhThanhs;
        List<DM_QuanHuyen> crr_Huyens;
        private MetaData MetaData { set; get; } = new MetaData();

        [CascadingParameter]
        private Error Error { set; get; }

        protected Confirmation DeleteConfirmation { set; get; }
        private int DeletedId { set; get; }

        bool isShow = false;
        bool isNew = false;
        protected override async Task OnInitializedAsync()
        {
            DM_TinhThanhs = await DMTTService.GetDMTinhThanh();
            tinhThanh = DM_TinhThanhs.FirstOrDefault();
            crr_Huyens = await DMQHService.GetDMQuanHuyenByTinh(tinhThanh.MaTinh);
            quanHuyen = crr_Huyens.FirstOrDefault();

           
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
            //quanHuyen = quanHuyens.ToList().Find(k => k.ID_quanHuyen == dangKyVaoTham.ID_quanHuyen);
            //benhnhan = BenhNhans.ToList().Find(bn => bn.MaBenhNhan == dangKyVaoTham.MaBenhNhan);
            //NgayTham = dangKyVaoTham.NgayTham;
            //SoThe = dangKyVaoTham.SoThe != null ? dangKyVaoTham.SoThe.ToString() : "";
            //isShow = true;
            //isNew = false;
        }

        async Task SelectedTinhThanh(DM_TinhThanh tinhthanh)
        {
            tinhThanh = tinhthanh;
            crr_Huyens = await DMQHService.GetDMQuanHuyenByTinh(tinhThanh.MaTinh);
            quanHuyen = crr_Huyens.FirstOrDefault();
            //benhnhan = BenhNhans.FirstOrDefault();
        }

       
        public void OnCancel()
        {
            isShow = false;
            isNew = false;
        }

        public void OnNewClick()
        {
            MaQuanHuyen = "";
            TenQuanHuyen = "";
            TenTat = "";
            isNew = true;
        }

        private async Task OnCreate()
        {
            bool result = false;
            if (isNew)
            {
                quanHuyen = new DM_QuanHuyen();
                quanHuyen.MaQuanHuyen = MaQuanHuyen;
                quanHuyen.TenQuanHuyen = TenQuanHuyen;
                quanHuyen.MaTinh = tinhThanh.MaTinh;
                quanHuyen.IsDeleted = false;
                result = await DMQHService.CreateQuanHuyen(quanHuyen);
            }
            else
            {
                quanHuyen.MaQuanHuyen = MaQuanHuyen;
                quanHuyen.TenQuanHuyen = TenQuanHuyen;
                quanHuyen.MaTinh = tinhThanh.MaTinh;
                quanHuyen.IsDeleted = false;
                result = await DMQHService.UpdateQuanHuyen(quanHuyen.MaQuanHuyen,quanHuyen);
            }
            if (result)
            {
                ToastService.ShowSuccess($"Cập nhật phường xã thành công.");
                await SelectedTinhThanh(tinhThanh);
            }
            else
            {
                ToastService.ShowError("Cập nhật phường xã không thành công.");
            }
        }

        void OnFocusedRowChanged(GridFocusedRowChangedEventArgs e)
        {
            quanHuyen = e.DataItem as DM_QuanHuyen;
            MaQuanHuyen = quanHuyen.MaQuanHuyen.ToString();
            TenQuanHuyen = quanHuyen.TenQuanHuyen;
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
                await DMQHService.DeleteQuanHuyen(quanHuyen.MaQuanHuyen);
                await SelectedTinhThanh(tinhThanh);
            }
        }
               
    }

   
}
