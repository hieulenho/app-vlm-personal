using ObjectDetection.Models.DTOs;
using System.Net.Http.Json;

namespace ObjectDetection.Services
{
    public interface IDoiTuongService
    {
        Task<List<DoiTuongDto>> GetAllAsync();
        Task<PagedResult<DoiTuongDto>?> GetPagedAsync(int pageIndex, int pageSize, string? search = null);
        Task<DoiTuongDto?> GetByIdAsync(int id);
        Task<DoiTuongDto?> CreateAsync(CreateDoiTuongDto dto, Microsoft.AspNetCore.Components.Forms.IBrowserFile? file);
        Task<DoiTuongDto?> UpdateAsync(int id, UpdateDoiTuongDto dto, Microsoft.AspNetCore.Components.Forms.IBrowserFile? file);
        Task<bool> DeleteAsync(int id);
    }

    public class DoiTuongService : IDoiTuongService
    {
        private readonly HttpClient _httpClient;
        private const string ApiUrl = "api/DoiTuong";

        public DoiTuongService(HttpClient httpClient)
        {
            _httpClient = httpClient;
        }

        public async Task<List<DoiTuongDto>> GetAllAsync()
        {
            var result = await _httpClient.GetFromJsonAsync<List<DoiTuongDto>>(ApiUrl);
            return result ?? new List<DoiTuongDto>();
        }

        public async Task<PagedResult<DoiTuongDto>?> GetPagedAsync(int pageIndex, int pageSize, string? search = null)
        {
            var url = $"{ApiUrl}/paged?pageIndex={pageIndex}&pageSize={pageSize}";
            if (!string.IsNullOrWhiteSpace(search)) url += "&search=" + Uri.EscapeDataString(search);
            var result = await _httpClient.GetFromJsonAsync<PagedResult<DoiTuongDto>>(url);
            return result;
        }

        public async Task<DoiTuongDto?> GetByIdAsync(int id)
        {
            return await _httpClient.GetFromJsonAsync<DoiTuongDto>($"{ApiUrl}/{id}");
        }

        public async Task<DoiTuongDto?> CreateAsync(CreateDoiTuongDto dto, Microsoft.AspNetCore.Components.Forms.IBrowserFile? file)
        {
            var content = new MultipartFormDataContent();
            
            if (dto.TenDoiTuong != null) content.Add(new StringContent(dto.TenDoiTuong), nameof(dto.TenDoiTuong));
            if (dto.Nhan != null) content.Add(new StringContent(dto.Nhan), nameof(dto.Nhan));
            if (dto.MoTa != null) content.Add(new StringContent(dto.MoTa), nameof(dto.MoTa));
            if (dto.MauNhan != null) content.Add(new StringContent(dto.MauNhan), nameof(dto.MauNhan));
            
            // If we have a file, send it as ImageFile
            if (file != null)
            {
                var fileContent = new StreamContent(file.OpenReadStream(10 * 1024 * 1024)); // 10MB limit
                fileContent.Headers.ContentType = new System.Net.Http.Headers.MediaTypeHeaderValue(file.ContentType);
                content.Add(fileContent, "ImageFile", file.Name);
            }
            // If no file but there is a link (e.g. keeping existing image logic, or if base64 logic still used for some reason), pass it
            else if (dto.LinkAnhDaiDienMinio != null)
            {
                 content.Add(new StringContent(dto.LinkAnhDaiDienMinio), nameof(dto.LinkAnhDaiDienMinio));
            }

            var response = await _httpClient.PostAsync(ApiUrl, content);
            if (response.IsSuccessStatusCode)
            {
                return await response.Content.ReadFromJsonAsync<DoiTuongDto>();
            }
            return null;
        }

        public async Task<DoiTuongDto?> UpdateAsync(int id, UpdateDoiTuongDto dto, Microsoft.AspNetCore.Components.Forms.IBrowserFile? file)
        {
            var content = new MultipartFormDataContent();
            
            if (dto.TenDoiTuong != null) content.Add(new StringContent(dto.TenDoiTuong), nameof(dto.TenDoiTuong));
            if (dto.Nhan != null) content.Add(new StringContent(dto.Nhan), nameof(dto.Nhan));
            if (dto.MoTa != null) content.Add(new StringContent(dto.MoTa), nameof(dto.MoTa));
            if (dto.MauNhan != null) content.Add(new StringContent(dto.MauNhan), nameof(dto.MauNhan));
            
            if (file != null)
            {
                var fileContent = new StreamContent(file.OpenReadStream(10 * 1024 * 1024));
                fileContent.Headers.ContentType = new System.Net.Http.Headers.MediaTypeHeaderValue(file.ContentType);
                content.Add(fileContent, "ImageFile", file.Name);
            }
            else if (dto.LinkAnhDaiDienMinio != null)
            {
                 content.Add(new StringContent(dto.LinkAnhDaiDienMinio), nameof(dto.LinkAnhDaiDienMinio));
            }

            var response = await _httpClient.PutAsync($"{ApiUrl}/{id}", content);
            if (response.IsSuccessStatusCode)
            {
                return await response.Content.ReadFromJsonAsync<DoiTuongDto>();
            }
            return null;
        }

        public async Task<bool> DeleteAsync(int id)
        {
            var response = await _httpClient.DeleteAsync($"{ApiUrl}/{id}");
            return response.IsSuccessStatusCode;
        }
    }
}
