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
    public partial class DMQuocGia
    {
        [Inject] private IDMQuocGiaService DMCBService { set; get; }
        [Inject] private IToastService ToastService { set; get; }

        [Inject] private IPatientApiClient PatientService { set; get; }


        IGrid Grid { get; set; }

        string MaQuocGia { get; set; }
        string TenQuocGia { get; set; }
        string TenTat { get; set; }
        string DienQuanLy { get; set; }




        DM_QuocGia quocGia = new DM_QuocGia();
        List<DM_QuocGia> dm_QuocGias;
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
            dm_QuocGias = await DMCBService.GetDMQuocGia();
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
            MaQuocGia = string.Empty;
            TenQuocGia = string.Empty;
            TenTat = string.Empty;
            DienQuanLy = string.Empty;
            isNew = true;
        }

        private async Task OnCreate()
        {
            bool result = false;
            if (isNew)
            {
                quocGia = new DM_QuocGia();
                quocGia.MaQuocGia = MaQuocGia;
                quocGia.TenQuocGia = TenQuocGia;
                quocGia.IsDeleted = false;
                result = await DMCBService.CreateQuocGia(quocGia);
            }
            else
            {
                quocGia.MaQuocGia = MaQuocGia;
                quocGia.TenQuocGia = TenQuocGia;
                quocGia.IsDeleted = false;
                result = await DMCBService.UpdateQuocGia(quocGia.ID_QuocGia, quocGia);
            }
            if (result)
            {
                ToastService.ShowSuccess($"Cập nhật quốc gia thành công.");
                dm_QuocGias = await DMCBService.GetDMQuocGia();
            }
            else
            {
                ToastService.ShowError("Cập nhật quốc gia không thành công.");
            }
        }

        void OnFocusedRowChanged(GridFocusedRowChangedEventArgs e)
        {
            quocGia = e.DataItem as DM_QuocGia;
            MaQuocGia = quocGia.MaQuocGia;
            TenQuocGia = quocGia.TenQuocGia;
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
                await DMCBService.DeleteQuocGia(quocGia.ID_QuocGia);
                dm_QuocGias = await DMCBService.GetDMQuocGia();
            }
        }

    }
}
