using Blazored.Toast.Services;
using DevExpress.Blazor;
using Microsoft.AspNetCore.Components;
using ObjectDetection.Api.Models;
using ObjectDetection.Models;
using ObjectDetection.Models.SeedWork;
using ObjectDetection.Components;
using ObjectDetection.Services;
using static System.Runtime.InteropServices.JavaScript.JSType;

namespace ObjectDetection.Pages
{
    public partial class RoleList
    {

        [Inject] private IRoleService RoleService { set; get; }
        [Inject] private IToastService ToastService { set; get; }



        IGrid Grid { get; set; }

        string RoleName { get; set; }
        string Description { get; set; }
      


        AspNetRole role = new AspNetRole();
        List<AspNetRole> roles;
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
            roles = await RoleService.GetRole();
            isNew = true;
        }

        public void OnCancel()
        {
            isShow = false;
            isNew = false;
        }

        public void OnNewClick()
        {
            RoleName = "";
            Description = "";
            isNew = true;
        }

        private async Task OnCreate()
        {
            bool result = false;
            if (isNew)
            {
                role = new AspNetRole();
                role.Name = RoleName;
                role.Description = Description;
               
                result = await RoleService.CreateRole(role);
            }
            else
            {
                role.Name = RoleName;
                role.Description = Description;
                result = await RoleService.UpdateRole(role.Id, role);
            }
            if (result)
            {
                ToastService.ShowSuccess($"Cập nhật nhóm người dùng thành công.");
                roles = await RoleService.GetRole();
            }
            else
            {
                ToastService.ShowError("Cập nhật cấp bậc không thành công.");
            }
        }

        void OnFocusedRowChanged(GridFocusedRowChangedEventArgs e)
        {
            role = e.DataItem as AspNetRole;
            RoleName = role.Name.ToString();
            Description = role.Description;
           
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
                await RoleService.DeleteRole(role.Id);
                roles = await RoleService.GetRole();
            }
        }
    }
}
