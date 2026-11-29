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

namespace ObjectDetection.Pages.DangKyRaVao
{
    public partial class DangKyRaVao
    {
        [Inject] private IDMKhoaPhongService DMKPService { set; get; }
        [Inject] private IToastService ToastService { set; get; }

        [Inject] private IPatientApiClient PatientService { set; get; }
        [Inject] private IDangKyRaVaoService DangKyRaVaoService { set; get; }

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
        DateTime TuNgay { get; set; }
        DateTime? DenNgay { get; set; }
        string DiaChi { get; set; }
        DateTime? NgayTraThe { get; set; }
        string? SoThe { get; set; }
        string NguoiDon { get; set; }
        int? NamSinh { get; set; }
        string search_Name { get; set; }
        string SoDienThoai { get; set; }

        ListSearchMode SearchMode { get; set; } = ListSearchMode.AutoSearch;
        ListSearchFilterCondition SearchFilterCondition { get; set; } = ListSearchFilterCondition.Contains;
        ListSearchTextParseMode SearchTextParseMode { get; set; } = ListSearchTextParseMode.GroupWordsByAnd;

        tbl_DangKyRaVao dangKyRaVao = new tbl_DangKyRaVao();
        tbl_DangKyRaVao deleted_DKRV = new tbl_DangKyRaVao();
        List<tbl_DangKyRaVao> dangKyRaVaos;
        private MetaData MetaData { set; get; } = new MetaData();

        private DangKyRaVaoSearch dangKyRaVaoSearch = new DangKyRaVaoSearch();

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
            //BenhNhans = await PatientService.GetBenhNhanByKhoaPhong(KhoaPhong.MaKhoaPhong);
            //benhnhan = BenhNhans.FirstOrDefault();
            dangKyRaVaoSearch.TuNgay = DateTime.Today.AddDays(-7);
            dangKyRaVaoSearch.DenNgay = DateTime.Today;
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
                dangKyRaVaoSearch.ID_PhongBan = searchKhoaPhong.ID_PhongBan;
               
                var pagingResponse = await DangKyRaVaoService.SearchDangKyRaVao(dangKyRaVaoSearch);
                dangKyRaVaos = pagingResponse.Items;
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
            //BenhNhans = await PatientService.GetBenhNhanByKhoaPhong(khoaphong.MaKhoaPhong);
            //benhnhan = BenhNhans.FirstOrDefault();
        }

        //async Task SelectedBenhNhan(BenhNhan selectBN)
        //{
        //    benhnhan = selectBN;
        //}

        public void ChooseUpDate(tbl_DangKyRaVao dataupdate)
        {
            dangKyRaVao = dataupdate;
            SelectedLoaiGiayTo = Data.Find(x => x.id_Loai == dangKyRaVao.LoaiGiayTo);
            SoGiayTo = dangKyRaVao.SoGiayTo;
            HoTen = dangKyRaVao.HoTen;
            NamSinh = dangKyRaVao.NamSinh != null ? dangKyRaVao.NamSinh : 0;
            DiaChi = dangKyRaVao.DiaChi;
            SoDienThoai = dangKyRaVao.SoDienThoai;
            KhoaPhong = KhoaPhongs.ToList().Find(k => k.ID_PhongBan == dangKyRaVao.ID_PhongBan);
            //benhnhan = BenhNhans.ToList().Find(bn => bn.MaBenhNhan == dangKyRaVao.MaBenhNhan);
            NguoiDon = dangKyRaVao.NguoiDon;
            TuNgay = dangKyRaVao.ThoiGianVao;
            DenNgay = dangKyRaVao.ThoiGianRa;
            SoThe = dangKyRaVao.SoThe != null ? dangKyRaVao.SoThe.ToString() : "";
            if (dangKyRaVao.ThoiGianTraThe != null)
                NgayTraThe = dangKyRaVao.ThoiGianTraThe;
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
            NguoiDon = null;
            TuNgay = DateTime.Now;
            DenNgay = null;
            SoThe = "";
            isNew = true;
        }

        private async Task OnCreateDangKyKham()
        {

            bool result = false;
            if (isNew)
            {
                dangKyRaVao = new tbl_DangKyRaVao();
                dangKyRaVao.LoaiGiayTo = SelectedLoaiGiayTo.id_Loai;
                dangKyRaVao.SoGiayTo = SoGiayTo;
                dangKyRaVao.HoTen = HoTen;
                dangKyRaVao.NamSinh = NamSinh;
                dangKyRaVao.DiaChi = DiaChi;
                dangKyRaVao.SoDienThoai = SoDienThoai;
                dangKyRaVao.ID_PhongBan = KhoaPhong.ID_PhongBan;
                //dangKyRaVao.MaBenhNhan = benhnhan.MaBenhNhan;
                dangKyRaVao.NguoiDon = NguoiDon;
                dangKyRaVao.ThoiGianVao = TuNgay;
                dangKyRaVao.ThoiGianRa = DenNgay;
                dangKyRaVao.SoThe = Convert.ToInt32(SoThe);
                dangKyRaVao.CreatedBy = userName;
                dangKyRaVao.DaTraThe = false;
                dangKyRaVao.IsDeleted = false;
                result = await DangKyRaVaoService.CreateDangKyRaVao(dangKyRaVao);
            }
            else
            {
                dangKyRaVao.LoaiGiayTo = SelectedLoaiGiayTo.id_Loai;
                dangKyRaVao.SoGiayTo = SoGiayTo;
                dangKyRaVao.HoTen = HoTen;
                dangKyRaVao.NamSinh = NamSinh;
                dangKyRaVao.DiaChi = DiaChi;
                dangKyRaVao.SoDienThoai = SoDienThoai;
                dangKyRaVao.ID_PhongBan = KhoaPhong.ID_PhongBan;
                //dangKyRaVao.MaBenhNhan = benhnhan.MaBenhNhan;
                dangKyRaVao.NguoiDon = NguoiDon;
                dangKyRaVao.ThoiGianVao = TuNgay;
                dangKyRaVao.ThoiGianRa = DenNgay;
                dangKyRaVao.SoThe = Convert.ToInt32(SoThe);
                dangKyRaVao.ModifiedBy = userName;
                dangKyRaVao.IsDeleted = false;
                if (NgayTraThe != null)
                {
                    dangKyRaVao.ThoiGianTraThe = NgayTraThe;
                    dangKyRaVao.DaTraThe = true;
                }
                result = await DangKyRaVaoService.UpdateDangKyRaVao(dangKyRaVao.ID, dangKyRaVao);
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

        public void OnDelete(tbl_DangKyRaVao deleted)
        {
            
            deleted_DKRV = deleted;
            deleted_DKRV.ModifiedBy = userName;
            DeleteConfirmation.Show();
        }
        public async Task OnConfirmDelete(bool deleteConfirmed)
        {
            if (deleteConfirmed)
            {
                await DangKyRaVaoService.DeleteDangKyRaVao(deleted_DKRV.ID);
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
