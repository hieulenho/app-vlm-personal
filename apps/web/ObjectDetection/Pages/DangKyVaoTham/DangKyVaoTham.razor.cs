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

namespace ObjectDetection.Pages.DangKyVaoTham
{
    public partial class DangKyVaoTham
    {
        [Inject] private IDMKhoaPhongService DMKPService { set; get; }
        [Inject] private IToastService ToastService { set; get; }

        [Inject] private IPatientApiClient PatientService { set; get; }
        [Inject] private IDangKyVaoThamService DangKyVaoThamService { set; get; }

        [Inject] private IUserApiClient UserApiClient { set; get; }
        [Inject]        private AuthenticationStateProvider AuthenticationStateProvider { set; get; }
        [Inject] private IProceduresService ProceduresService { set; get; }

        List<LoaiGiayTo> Data { get; set; }
        LoaiGiayTo SelectedLoaiGiayTo { get; set; }

        IEnumerable<DM_PhongBan> KhoaPhongs { get; set; }
        DM_PhongBan KhoaPhong { get; set; }
        DM_PhongBan searchKhoaPhong;

        IEnumerable<BenhNhan> BenhNhans { get; set; }
        BenhNhan benhnhan;

        IGrid Grid { get; set; }
        IEnumerable<EditableEmployee> DataSource { get; set; }

        DateTime? DateTimeStart { get; set; }
        DateTime? DateTimeEnd { get; set; }
        string SoGiayTo { get; set; }
        string HoTen { get; set; }
        DateTime? NgayTham { get; set; }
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

        tbl_DangKyVaoTham dangKyVaoTham = new tbl_DangKyVaoTham();
        tbl_DangKyVaoTham deleted_DKVT = new tbl_DangKyVaoTham();
        List<tbl_DangKyVaoTham> dangKyVaoThams;
        private MetaData MetaData { set; get; } = new MetaData();

        private DangKyVaoThamSearch dangKyVaoThamSearch = new DangKyVaoThamSearch();

        [CascadingParameter]
        private Error Error { set; get; }

        protected Confirmation DeleteConfirmation { set; get; }
        private int DeletedId { set; get; }

        bool isShow = false;
        bool isNew = false;
        const string ExportFileName = "ExportResult";
        string userName = "", strCaption = "";
        protected override async Task OnInitializedAsync()
        {
            var authState = await AuthenticationStateProvider.GetAuthenticationStateAsync();
            userName = authState.User.Identity.Name;
            KhoaPhongs = await DMKPService.GetDMKhoaPhong();
            KhoaPhong = KhoaPhongs.FirstOrDefault();
            BenhNhans = await PatientService.GetBenhNhanByKhoaPhong(KhoaPhong.MaKhoaPhong);
            benhnhan = BenhNhans.FirstOrDefault();
            dangKyVaoThamSearch.TuNgay = DateTime.Today.AddDays(-7);
            dangKyVaoThamSearch.DenNgay = DateTime.Today;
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
                dangKyVaoThamSearch.ID_KhoaPhong = searchKhoaPhong.ID_PhongBan;
                var pagingResponse = await DangKyVaoThamService.SearchDangKyVaoTham(dangKyVaoThamSearch);
                dangKyVaoThams = pagingResponse.Items;
                MetaData = pagingResponse.MetaData;
            }
            catch (Exception ex)
            {
                Error.ProcessError(ex);
            }
        }

        async Task  SelectedKhoaPhong(DM_PhongBan khoaphong)
        {
            Console.WriteLine("Xem khoa:",khoaphong);
            KhoaPhong = khoaphong;
            BenhNhans = await PatientService.GetBenhNhanByKhoaPhong(khoaphong.MaKhoaPhong);
            benhnhan = BenhNhans.FirstOrDefault();
        }

        async Task SelectedBenhNhan(BenhNhan selectBN)
        {
            benhnhan = selectBN;
        }

        async Task ChooseUpDate(tbl_DangKyVaoTham dataupdate)
        {
            dangKyVaoTham = dataupdate;
            SelectedLoaiGiayTo = Data.Find(x => x.id_Loai == dangKyVaoTham.LoaiGiayTo);
            SoGiayTo = dangKyVaoTham.SoGiayTo;
            HoTen = dangKyVaoTham.HoTen;
            NamSinh = dangKyVaoTham.NamSinh != null ? dangKyVaoTham.NamSinh : 0;
            DiaChi = dangKyVaoTham.DiaChi;
            SoDienThoai = dangKyVaoTham.SoDienThoai;
            KhoaPhong = KhoaPhongs.ToList().Find(k => k.ID_PhongBan == dangKyVaoTham.ID_KhoaPhong);
            BenhNhans = await PatientService.GetBenhNhanByKhoaPhong(KhoaPhong.MaKhoaPhong);
            benhnhan = BenhNhans.ToList().Find(bn => bn.MaBenhNhan == dangKyVaoTham.MaBenhNhan);
            NgayTham = dangKyVaoTham.NgayTham;
            SoThe = dangKyVaoTham.SoThe != null ? dangKyVaoTham.SoThe.ToString() : "";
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
            NgayTham = null;
            SoThe = "";
            isNew = true;
        }

        private async Task OnCreateDangKyKham()
        {
            
            bool result = false;
            if (isNew)
            {
                dangKyVaoTham = new tbl_DangKyVaoTham();
                dangKyVaoTham.LoaiGiayTo = SelectedLoaiGiayTo.id_Loai;
                dangKyVaoTham.SoGiayTo = SoGiayTo;
                dangKyVaoTham.HoTen = HoTen;
                dangKyVaoTham.NamSinh = NamSinh;
                dangKyVaoTham.DiaChi = DiaChi;
                dangKyVaoTham.SoDienThoai = SoDienThoai;
                dangKyVaoTham.ID_KhoaPhong = KhoaPhong.ID_PhongBan;
                dangKyVaoTham.MaBenhNhan = benhnhan.MaBenhNhan;
                dangKyVaoTham.HoTenBenhNhan = benhnhan.HoTen;
                dangKyVaoTham.NgayTham = NgayTham;
                dangKyVaoTham.SoThe = Convert.ToInt32(SoThe);
                dangKyVaoTham.CreatedBy = userName;
                dangKyVaoTham.DaTraThe = false;
                dangKyVaoTham.IsDeleted = false;
                result = await DangKyVaoThamService.CreateDangKyVaoTham(dangKyVaoTham);
            }
            else
            {
                dangKyVaoTham.LoaiGiayTo = SelectedLoaiGiayTo.id_Loai;
                dangKyVaoTham.SoGiayTo = SoGiayTo;
                dangKyVaoTham.HoTen = HoTen;
                dangKyVaoTham.NamSinh = NamSinh;
                dangKyVaoTham.DiaChi = DiaChi;
                dangKyVaoTham.SoDienThoai = SoDienThoai;
                dangKyVaoTham.ID_KhoaPhong = KhoaPhong.ID_PhongBan;
                if(benhnhan != null)
                {
                    dangKyVaoTham.MaBenhNhan = benhnhan.MaBenhNhan;
                    dangKyVaoTham.HoTenBenhNhan = benhnhan.HoTen;
                }    
               
                dangKyVaoTham.NgayTham = NgayTham;
                dangKyVaoTham.SoThe = Convert.ToInt32(SoThe);
                dangKyVaoTham.ModifiedBy = userName;
                dangKyVaoTham.IsDeleted = false;
                if (NgayTraThe != null)
                {
                    dangKyVaoTham.ThoiGianTraThe = NgayTraThe;
                    dangKyVaoTham.DaTraThe = true;
                }
                result = await DangKyVaoThamService.UpdateDangKyVaoTham(dangKyVaoTham.ID, dangKyVaoTham);
            }
            if (result)
            {
                
                ToastService.ShowSuccess($"Cap nhat dang ky vao tham benh nhan thanh cong.");
                if (!isNew) await SearchList();
            }
            else
            {
                ToastService.ShowError("Cap nhat dang ky vao tham benh nhan khong thanh cong.");
            }
        }
    
        public void OnDelete(tbl_DangKyVaoTham deleted)
        {
            deleted_DKVT = deleted;
            deleted_DKVT.ModifiedBy = userName;
            DeleteConfirmation.Show();
        }
        public async Task OnConfirmDelete(bool deleteConfirmed)
        {
            if (deleteConfirmed)
            {
                await DangKyVaoThamService.DeleteDangKyVaoTham(deleted_DKVT.ID);
                await SearchList();
            }
        }

        async Task ExportXlsxItem_Click()
        {
            await Grid.ExportToXlsxAsync(ExportFileName);
        }
        async Task ExportXlsItem_Click()
        {
            await Grid.ExportToXlsAsync(ExportFileName);
        }
        async Task ExportCsvItem_Click()
        {
            await Grid.ExportToCsvAsync(ExportFileName);
        }

        public class LoaiGiayTo
        {
            public int id_Loai { get; set; }
            public string ten_Loai { get; set; }
        }

        public class EditableEmployee
        {
            public int EmployeeId { get; set; }
            public string LastName { get; set; }
            public string FirstName { get; set; }
            public string Title { get; set; }
            public string TitleOfCourtesy { get; set; }
            public Nullable<System.DateTime> BirthDate { get; set; }
            public Nullable<System.DateTime> HireDate { get; set; }
            public string Address { get; set; }
            public string City { get; set; }
            public string Region { get; set; }
            public string PostalCode { get; set; }
            public string Country { get; set; }
            public string HomePhone { get; set; }
            public string Extension { get; set; }
            public byte[] Photo { get; set; }
            public string Notes { get; set; }
            public Nullable<int> ReportsTo { get; set; }
            public string PhotoPath { get; set; }
            public EditableEmployee Clone()
            {
                return (EditableEmployee)MemberwiseClone();
            }
        }
    }
}
