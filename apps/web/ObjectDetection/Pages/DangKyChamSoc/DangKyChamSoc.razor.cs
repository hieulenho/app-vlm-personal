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
using Microsoft.AspNetCore.Components.Authorization;

namespace ObjectDetection.Pages.DangKyChamSoc
{
    public partial class DangKyChamSoc
    {
        [Inject] private IDMKhoaPhongService DMKPService { set; get; }
        [Inject] private IToastService ToastService { set; get; }

        [Inject] private IPatientApiClient PatientService { set; get; }
        [Inject] private IDangKyChamSocService DangKyChamSocService { set; get; }

        [Inject] private AuthenticationStateProvider AuthenticationStateProvider { set; get; }
        List<LoaiGiayTo> Data { get; set; }
        LoaiGiayTo SelectedLoaiGiayTo { get; set; }

        IEnumerable<DM_PhongBan> KhoaPhongs { get; set; }
        DM_PhongBan KhoaPhong { get; set; }
        DM_PhongBan searchKhoaPhong;

        IEnumerable<BenhNhan> BenhNhans { get; set; }
        BenhNhan benhnhan;

        IGrid Grid { get; set; }
       

        DateTime? DateTimeStart { get; set; }
        DateTime? DateTimeEnd { get; set; }
        string SoGiayTo { get; set; }
        string HoTen { get; set; }
        DateTime? TuNgay { get; set; }
        DateTime? DenNgay { get; set; }
        string DiaChi { get; set; }
        DateTime? NgayTraThe { get; set; }
        string? SoThe { get; set; }
        string BenhNhan { get; set; }
        int? NamSinh { get; set; }
        string search_Name { get; set; }
        string SoDienThoai { get; set; }

        ListSearchMode SearchMode { get; set; } = ListSearchMode.AutoSearch;
        ListSearchFilterCondition SearchFilterCondition { get; set; } = ListSearchFilterCondition.Contains;
        ListSearchTextParseMode SearchTextParseMode { get; set; } = ListSearchTextParseMode.GroupWordsByAnd;

        tbl_DangKyChamSoc dangKyChamSoc = new tbl_DangKyChamSoc();
        tbl_DangKyChamSoc deleted_DKCS = new tbl_DangKyChamSoc();
        List<tbl_DangKyChamSoc> dangKyChamSocs;
        private MetaData MetaData { set; get; } = new MetaData();

        private DangKyChamSocSearch dangKyChamSocSearch = new DangKyChamSocSearch();

        [CascadingParameter]
        private Error Error { set; get; }

        protected Confirmation DeleteConfirmation { set; get; }
        private int DeletedId { set; get; }

        bool isShow = false;
        bool isNew = false;
        const string ExportFileName = "ExportResult";
        string userName = "";
        protected override async Task OnInitializedAsync()
        {
            var authState = await AuthenticationStateProvider.GetAuthenticationStateAsync();
            userName = authState.User.Identity.Name;

            KhoaPhongs = await DMKPService.GetDMKhoaPhong();
            KhoaPhong = KhoaPhongs.FirstOrDefault();
            BenhNhans = await PatientService.GetBenhNhanByKhoaPhong(KhoaPhong.MaKhoaPhong);
            benhnhan = BenhNhans.FirstOrDefault();
            dangKyChamSocSearch.TuNgay = DateTime.Today.AddDays(-7);
            dangKyChamSocSearch.DenNgay = DateTime.Today;
            Data = new List<LoaiGiayTo>();
            LoaiGiayTo lgt = new LoaiGiayTo();
            lgt.id_Loai = 1;
            lgt.ten_Loai = "CCCD";
            Data.Add(lgt);
            lgt = new LoaiGiayTo();
            lgt.id_Loai = 2;
            lgt.ten_Loai = "GPLX";
            Data.Add(lgt);
            Console.WriteLine("Xem khoa 0:", KhoaPhong);
        }

        private async Task SearchList()
        {
            try
            {
                dangKyChamSocSearch.ID_KhoaPhong = searchKhoaPhong.ID_PhongBan;
               
                var pagingResponse = await DangKyChamSocService.SearchDangKyChamSoc(dangKyChamSocSearch);
                dangKyChamSocs = pagingResponse.Items;
                MetaData = pagingResponse.MetaData;
            }
            catch (Exception ex)
            {
                Error.ProcessError(ex);
            }
        }

        async Task SelectedKhoaPhong(DM_PhongBan khoaphong)
        {
            Console.WriteLine("Xem khoa:", khoaphong);
            KhoaPhong = khoaphong;
            BenhNhans = await PatientService.GetBenhNhanByKhoaPhong(khoaphong.MaKhoaPhong);
            benhnhan = BenhNhans.FirstOrDefault();
        }

        async Task SelectedBenhNhan(BenhNhan selectBN)
        {
            benhnhan = selectBN;
        }

        public void ChooseUpDate(tbl_DangKyChamSoc dataupdate)
        {
            dangKyChamSoc = dataupdate;
            SelectedLoaiGiayTo = Data.Find(x => x.id_Loai == dangKyChamSoc.LoaiGiayTo);
            SoGiayTo = dangKyChamSoc.SoGiayTo;
            HoTen = dangKyChamSoc.HoTen;
            NamSinh = dangKyChamSoc.NamSinh != null ? dangKyChamSoc.NamSinh : 0;
            DiaChi = dangKyChamSoc.DiaChi;
            SoDienThoai = dangKyChamSoc.SoDienThoai;
            KhoaPhong = KhoaPhongs.ToList().Find(k => k.ID_PhongBan == dangKyChamSoc.ID_KhoaPhong);
            benhnhan = BenhNhans.ToList().Find(bn => bn.MaBenhNhan == dangKyChamSoc.MaBenhNhan);
            TuNgay = dangKyChamSoc.TuNgay;
            DenNgay = dangKyChamSoc.DenNgay;
            SoThe = dangKyChamSoc.SoThe != null ? dangKyChamSoc.SoThe.ToString() : "";
            isShow = true;
            isNew = false;
        }

        public void OnCancel()
        {
            isShow = false;
            isNew = false;
        }

        public void OnNewClick()
        {
            isShow = true;
            SelectedLoaiGiayTo = null;
            SoGiayTo = "";
            HoTen = "";
            NamSinh = null;
            DiaChi = "";
            SoDienThoai = "";
            KhoaPhong = null;
            benhnhan = null;
            TuNgay = null;
            DenNgay = null;
            SoThe = "";
            isNew = true;
        }

        private async Task OnCreateDangKyKham()
        {

            bool result = false;
            if (isNew)
            {
                dangKyChamSoc = new tbl_DangKyChamSoc();
                dangKyChamSoc.LoaiGiayTo = SelectedLoaiGiayTo.id_Loai;
                dangKyChamSoc.SoGiayTo = SoGiayTo;
                dangKyChamSoc.HoTen = HoTen;
                dangKyChamSoc.NamSinh = NamSinh;
                dangKyChamSoc.DiaChi = DiaChi;
                dangKyChamSoc.SoDienThoai = SoDienThoai;
                dangKyChamSoc.ID_KhoaPhong = KhoaPhong.ID_PhongBan;
                dangKyChamSoc.MaBenhNhan = benhnhan.MaBenhNhan;
                dangKyChamSoc.HoTenBenhNhan = benhnhan.HoTen;
                dangKyChamSoc.TuNgay = TuNgay;
                dangKyChamSoc.DenNgay = DenNgay;
                dangKyChamSoc.SoThe = Convert.ToInt32(SoThe);
                dangKyChamSoc.CreatedBy = userName;
                dangKyChamSoc.DaTraThe = false;
                dangKyChamSoc.IsDeleted = false;
                result = await DangKyChamSocService.CreateDangKyChamSoc(dangKyChamSoc);
            }
            else
            {
                dangKyChamSoc.LoaiGiayTo = SelectedLoaiGiayTo.id_Loai;
                dangKyChamSoc.SoGiayTo = SoGiayTo;
                dangKyChamSoc.HoTen = HoTen;
                dangKyChamSoc.NamSinh = NamSinh;
                dangKyChamSoc.DiaChi = DiaChi;
                dangKyChamSoc.SoDienThoai = SoDienThoai;
                dangKyChamSoc.ID_KhoaPhong = KhoaPhong.ID_PhongBan;
                if (benhnhan != null)
                {
                    dangKyChamSoc.MaBenhNhan = benhnhan.MaBenhNhan;
                    dangKyChamSoc.HoTenBenhNhan = benhnhan.HoTen;
                }
                dangKyChamSoc.ModifiedBy = userName;
                dangKyChamSoc.TuNgay = TuNgay;
                dangKyChamSoc.DenNgay = DenNgay;
                dangKyChamSoc.SoThe = Convert.ToInt32(SoThe);

                dangKyChamSoc.IsDeleted = false;
                if (NgayTraThe != null)
                {
                    dangKyChamSoc.ThoiGianTraThe = NgayTraThe;
                    dangKyChamSoc.DaTraThe = true;
                }
                result = await DangKyChamSocService.UpdateDangKyChamSoc(dangKyChamSoc.ID, dangKyChamSoc);
            }
            if (result)
            {

                ToastService.ShowSuccess($"Cập nhật đăng ký chăm sóc bệnh nhân thành công.");
                if (!isNew) await SearchList();
            }
            else
            {
                ToastService.ShowError("Cập nhật đăng ký chăm sóc bệnh nhân không thành công.");
            }
        }

        public void OnDelete(tbl_DangKyChamSoc deleted)
        {
            deleted.ModifiedBy = userName;
            deleted_DKCS = deleted;
            DeleteConfirmation.Show();
        }
        public async Task OnConfirmDelete(bool deleteConfirmed)
        {
            if (deleteConfirmed)
            {
                await DangKyChamSocService.DeleteDangKyChamSoc(deleted_DKCS.ID);
                await SearchList();
            }
        }

        async Task ExportXlsxItem_Click()
        {
            await Grid.ExportToXlsxAsync(ExportFileName);
        }

        public class LoaiGiayTo
        {
            public int id_Loai { get; set; }
            public string ten_Loai { get; set; }
        }

        
    }
}
