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
    public partial class DMTinhThanh
    {
        [Inject] private IDMTinhThanhService DMTTService { set; get; }
        [Inject] private IToastService ToastService { set; get; }

        IGrid Grid { get; set; }
       
        string MatinhThanh{ get; set; }
        string TentinhThanh { get; set; }
        string TenTat { get; set; }
     

        DM_TinhThanh tinhThanh = new DM_TinhThanh();
        List<DM_TinhThanh> DM_TinhThanhs;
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
            //tinhThanh = tinhThanhs.ToList().Find(k => k.ID_tinhThanh == dangKyVaoTham.ID_tinhThanh);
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
            MatinhThanh = "";
            TentinhThanh = "";
            TenTat = "";
            isNew = true;
        }

        private async Task OnCreate()
        {
            bool result = false;
            if (isNew)
            {
                tinhThanh = new DM_TinhThanh();
                tinhThanh.MaTinh = MatinhThanh;
                tinhThanh.TenTinh= TentinhThanh;
                tinhThanh.IsDeleted = false;
                result = await DMTTService.CreateTinhThanh(tinhThanh);
            }
            else
            {
                tinhThanh.MaTinh = MatinhThanh;
                tinhThanh.TenTinh = TentinhThanh;
                tinhThanh.IsDeleted = false;
                result = await DMTTService.UpdateTinhThanh(tinhThanh.MaTinh,tinhThanh);
            }
            if (result)
            {
                ToastService.ShowSuccess($"Cập nhật phường xã thành công.");
                DM_TinhThanhs = await DMTTService.GetDMTinhThanh();
            }
            else
            {
                ToastService.ShowError("Cập nhật phường xã không thành công.");
            }
        }

        void OnFocusedRowChanged(GridFocusedRowChangedEventArgs e)
        {
            tinhThanh = e.DataItem as DM_TinhThanh;
            MatinhThanh = tinhThanh.MaTinh.ToString();
            TentinhThanh = tinhThanh.TenTinh;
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
                await DMTTService.DeleteTinhThanh(tinhThanh.MaTinh);
                DM_TinhThanhs = await DMTTService.GetDMTinhThanh();
            }
        }
               
    }

   
}
