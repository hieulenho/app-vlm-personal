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
    public partial class DMPhuongXa
    {
        [Inject] private IDMPhuongXaService DMPXService { set; get; }
        [Inject] private IDMQuanHuyenService DMQHService { set; get; }
        [Inject] private IDMTinhThanhService DMTTService { set; get; }
        [Inject] private IToastService ToastService { set; get; }

        IGrid Grid { get; set; }
       
        string MaPhuongXa{ get; set; }
        string TenPhuongXa { get; set; }
        string TenTat { get; set; }
     

        DM_PhuongXa phuongXa = new DM_PhuongXa();
        DM_QuanHuyen quanHuyen = new DM_QuanHuyen();
        DM_TinhThanh tinhThanh = new DM_TinhThanh();
        List<DM_PhuongXa> DM_PhuongXas;
        List<DM_QuanHuyen> DM_QuanHuyens;
        List<DM_TinhThanh> DM_TinhThanhs;
        List<DM_PhuongXa> crr_Xas;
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
            DM_QuanHuyens = await DMQHService.GetDMQuanHuyen();
            crr_Huyens = DM_QuanHuyens.Where(x => x.MaTinh == tinhThanh.MaTinh).ToList();
            quanHuyen = crr_Huyens.FirstOrDefault();

            //DM_PhuongXas = await DMPXService.GetDMPhuongXa();
            crr_Xas = await DMPXService.GetDMPhuongXaByQuanHuyen(quanHuyen.MaQuanHuyen);
            phuongXa = crr_Xas.FirstOrDefault();
            //listPhuongXas = await DMPXService.GetDanhSachPhuongXa().Result.Select(x => x.MaQuanHuyen == quanHuyen.MaQuanHuyen).ToList();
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
            //PhuongXa = PhuongXas.ToList().Find(k => k.ID_phuongXa == dangKyVaoTham.ID_PhuongXa);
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

        async Task SelectedQuanHuyen(DM_QuanHuyen quanhuyen)
        {
            quanHuyen = quanhuyen;
            //crr_Xas = DM_PhuongXas.Where(x => x.MaQuanHuyen == quanHuyen.MaQuanHuyen).ToList();
            //phuongXa = crr_Xas.FirstOrDefault();
            crr_Xas = await DMPXService.GetDMPhuongXaByQuanHuyen(quanHuyen.MaQuanHuyen);
            phuongXa = crr_Xas.FirstOrDefault();
        }
        public void OnCancel()
        {
            isShow = false;
            isNew = false;
        }

        public void OnNewClick()
        {
            MaPhuongXa = "";
            TenPhuongXa = "";
            TenTat = "";
            isNew = true;
        }

        private async Task OnCreate()
        {
            bool result = false;
            if (isNew)
            {
                phuongXa = new DM_PhuongXa();
                phuongXa.MaPhuongXa = MaPhuongXa;
                phuongXa.TenPhuongXa = TenPhuongXa;
                phuongXa.MaQuanHuyen = quanHuyen.MaQuanHuyen;
                phuongXa.IsDeleted = false;
                result = await DMPXService.CreatePhuongXa(phuongXa);
            }
            else
            {
                phuongXa.MaPhuongXa = MaPhuongXa;
                phuongXa.MaPhuongXa = MaPhuongXa;
                phuongXa.TenPhuongXa = TenPhuongXa;
                phuongXa.MaQuanHuyen = quanHuyen.MaQuanHuyen;
                phuongXa.IsDeleted = false;
                result = await DMPXService.UpdatePhuongXa(phuongXa.MaPhuongXa,phuongXa);
            }
            if (result)
            {
                ToastService.ShowSuccess($"Cập nhật phường xã thành công.");
                await SelectedQuanHuyen(quanHuyen);
            }
            else
            {
                ToastService.ShowError("Cập nhật phường xã không thành công.");
            }
        }

        void OnFocusedRowChanged(GridFocusedRowChangedEventArgs e)
        {
            phuongXa = e.DataItem as DM_PhuongXa;
            MaPhuongXa = phuongXa.MaPhuongXa.ToString();
            TenPhuongXa = phuongXa.TenPhuongXa;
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
                await DMPXService.DeletePhuongXa(phuongXa.MaPhuongXa);
                await SelectedQuanHuyen(quanHuyen);
            }
        }
               
    }

   
}
