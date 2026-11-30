using System;
using System.Collections.Generic;
using Microsoft.EntityFrameworkCore;
using ObjectDetection.Api.Models;
using Pomelo.EntityFrameworkCore.MySql.Scaffolding.Internal;

namespace ObjectDetection.Api.Data;

public partial class ObjectDetectContext : DbContext
{
    public ObjectDetectContext()
    {
    }

    public ObjectDetectContext(DbContextOptions<ObjectDetectContext> options)
        : base(options)
    {
    }

    public virtual DbSet<Anh> Anhs { get; set; }

    public virtual DbSet<DoiTuong> DoiTuongs { get; set; }

    public virtual DbSet<DoiTuongAnh> DoiTuongAnhs { get; set; }

    public virtual DbSet<DoiTuongVideo> DoiTuongVideos { get; set; }

    public virtual DbSet<KetQuaNhanDang> KetQuaNhanDangs { get; set; }

    public virtual DbSet<KhoangThoiGianPhatHien> KhoangThoiGianPhatHiens { get; set; }

    public virtual DbSet<NguoiDung> NguoiDungs { get; set; }

    public virtual DbSet<NguonDuLieu> NguonDuLieus { get; set; }

    public virtual DbSet<PhienNhanDang> PhienNhanDangs { get; set; }

    public virtual DbSet<PhienNhanDangNhatKy> PhienNhanDangNhatKies { get; set; }

    public virtual DbSet<Video> Videos { get; set; }

    public virtual DbSet<VideoLuuLai> VideoLuuLais { get; set; }


    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder
            .UseCollation("utf8mb4_unicode_ci")
            .HasCharSet("utf8mb4");

        modelBuilder.Entity<Anh>(entity =>
        {
            entity.HasKey(e => e.IdAnh).HasName("PRIMARY");

            entity.ToTable("anh");

            entity.Property(e => e.IdAnh).HasColumnName("id_anh");
            entity.Property(e => e.DuLieuAnh)
                .HasMaxLength(100)
                .HasColumnName("du_lieu_anh");
        });

        modelBuilder.Entity<DoiTuong>(entity =>
        {
            entity.HasKey(e => e.IdDoiTuong).HasName("PRIMARY");

            entity.ToTable("doi_tuong");

            entity.Property(e => e.IdDoiTuong).HasColumnName("id_doi_tuong");
            entity.Property(e => e.LinkAnhDaiDienMinio)
                .HasMaxLength(100)
                .HasColumnName("link_anh_dai_dien_minio");
            entity.Property(e => e.MauNhan)
                .HasMaxLength(100)
                .HasColumnName("mau_nhan");
            entity.Property(e => e.MoTa)
                .HasMaxLength(100)
                .HasColumnName("mo_ta");
            entity.Property(e => e.Nhan)
                .HasMaxLength(100)
                .HasColumnName("nhan");
            entity.Property(e => e.TenDoiTuong)
                .HasMaxLength(100)
                .HasColumnName("ten_doi_tuong");
        });

        modelBuilder.Entity<DoiTuongAnh>(entity =>
        {
            entity.HasKey(e => new { e.IdAnh, e.IdDoiTuong })
                .HasName("PRIMARY")
                .HasAnnotation("MySql:IndexPrefixLength", new[] { 0, 0 });

            entity.ToTable("doi_tuong_anh");

            entity.HasIndex(e => e.IdDoiTuong, "doi_tuong_anh_doi_tuong_FK");

            entity.Property(e => e.IdAnh).HasColumnName("id_anh");
            entity.Property(e => e.IdDoiTuong).HasColumnName("id_doi_tuong");
            entity.Property(e => e.LinkAnhMinio)
                .HasMaxLength(100)
                .HasColumnName("link_anh_minio");
            entity.Property(e => e.Nhan)
                .HasMaxLength(100)
                .HasColumnName("nhan");

            entity.HasOne(d => d.IdAnhNavigation).WithMany(p => p.DoiTuongAnhs)
                .HasForeignKey(d => d.IdAnh)
                .OnDelete(DeleteBehavior.ClientSetNull)
                .HasConstraintName("doi_tuong_anh_anh_FK");

            entity.HasOne(d => d.IdDoiTuongNavigation).WithMany(p => p.DoiTuongAnhs)
                .HasForeignKey(d => d.IdDoiTuong)
                .OnDelete(DeleteBehavior.ClientSetNull)
                .HasConstraintName("doi_tuong_anh_doi_tuong_FK");
        });

        modelBuilder.Entity<DoiTuongVideo>(entity =>
        {
            entity.HasKey(e => new { e.IdVideo, e.IdDoiTuong })
                .HasName("PRIMARY")
                .HasAnnotation("MySql:IndexPrefixLength", new[] { 0, 0 });

            entity.ToTable("doi_tuong_video");

            entity.HasIndex(e => e.IdDoiTuong, "doi_tuong_video_doi_tuong_FK");

            entity.Property(e => e.IdVideo).HasColumnName("id_video");
            entity.Property(e => e.IdDoiTuong).HasColumnName("id_doi_tuong");
            entity.Property(e => e.LinkVideoMinio)
                .HasMaxLength(100)
                .HasColumnName("link_video_minio");
            entity.Property(e => e.Nhan)
                .HasMaxLength(100)
                .HasColumnName("nhan");

            entity.HasOne(d => d.IdDoiTuongNavigation).WithMany(p => p.DoiTuongVideos)
                .HasForeignKey(d => d.IdDoiTuong)
                .OnDelete(DeleteBehavior.ClientSetNull)
                .HasConstraintName("doi_tuong_video_doi_tuong_FK");

            entity.HasOne(d => d.IdVideoNavigation).WithMany(p => p.DoiTuongVideos)
                .HasForeignKey(d => d.IdVideo)
                .OnDelete(DeleteBehavior.ClientSetNull)
                .HasConstraintName("doi_tuong_video_video_FK");
        });

        modelBuilder.Entity<KetQuaNhanDang>(entity =>
        {
            entity.HasKey(e => e.IdKetQuaNhanDang).HasName("PRIMARY");

            entity.ToTable("ket_qua_nhan_dang");

            entity.HasIndex(e => e.IdDoiTuong, "ket_qua_nhan_dang_doi_tuong_FK");

            entity.HasIndex(e => e.IdNhatKyPhien, "ket_qua_nhan_dang_phien_nhan_dang_nhat_ky_FK");

            entity.Property(e => e.IdKetQuaNhanDang).HasColumnName("id_ket_qua_nhan_dang");
            entity.Property(e => e.Frame)
                .HasMaxLength(100)
                .HasColumnName("frame");
            entity.Property(e => e.IdDoiTuong).HasColumnName("id_doi_tuong");
            entity.Property(e => e.IdNhatKyPhien).HasColumnName("id_nhat_ky_phien");
            entity.Property(e => e.KichThuocX)
                .HasMaxLength(100)
                .HasColumnName("kich_thuoc_x");
            entity.Property(e => e.KichThuocY)
                .HasMaxLength(100)
                .HasColumnName("kich_thuoc_y");
            entity.Property(e => e.ViTriX)
                .HasMaxLength(100)
                .HasColumnName("vi_tri_x");
            entity.Property(e => e.ViTriY)
                .HasMaxLength(100)
                .HasColumnName("vi_tri_y");

            entity.HasOne(d => d.IdDoiTuongNavigation).WithMany(p => p.KetQuaNhanDangs)
                .HasForeignKey(d => d.IdDoiTuong)
                .HasConstraintName("ket_qua_nhan_dang_doi_tuong_FK");

            entity.HasOne(d => d.IdNhatKyPhienNavigation).WithMany(p => p.KetQuaNhanDangs)
                .HasForeignKey(d => d.IdNhatKyPhien)
                .HasConstraintName("ket_qua_nhan_dang_phien_nhan_dang_nhat_ky_FK");
        });

        modelBuilder.Entity<KhoangThoiGianPhatHien>(entity =>
        {
            entity.HasKey(e => e.IdKhoangThoiGian).HasName("PRIMARY");

            entity.ToTable("khoang_thoi_gian_phat_hien");

            entity.HasIndex(e => e.IdNhatKyPhien, "khoang_thoi_gian_phat_hien_phien_nhan_dang_nhat_ky_FK");

            entity.Property(e => e.IdKhoangThoiGian).HasColumnName("id_khoang_thoi_gian");
            entity.Property(e => e.FrameBatDau)
                .HasMaxLength(100)
                .HasColumnName("frame_bat_dau");
            entity.Property(e => e.FrameKetThuc)
                .HasMaxLength(100)
                .HasColumnName("frame_ket_thuc");
            entity.Property(e => e.IdNhatKyPhien).HasColumnName("id_nhat_ky_phien");
            entity.Property(e => e.MauSac)
                .HasMaxLength(100)
                .HasColumnName("mau_sac");

            entity.HasOne(d => d.IdNhatKyPhienNavigation).WithMany(p => p.KhoangThoiGianPhatHiens)
                .HasForeignKey(d => d.IdNhatKyPhien)
                .HasConstraintName("khoang_thoi_gian_phat_hien_phien_nhan_dang_nhat_ky_FK");
        });

        modelBuilder.Entity<NguoiDung>(entity =>
        {
            entity.HasKey(e => e.IdNguoiDung).HasName("PRIMARY");

            entity.ToTable("nguoi_dung");

            entity.Property(e => e.IdNguoiDung)
                .HasMaxLength(50)
                .HasColumnName("id_nguoi_dung");
            entity.Property(e => e.Email)
                .HasMaxLength(100)
                .HasColumnName("email");
            entity.Property(e => e.MatKhauHash)
                .HasMaxLength(255)
                .HasColumnName("mat_khau_hash");
            entity.Property(e => e.TenNguoidung)
                .HasMaxLength(100)
                .HasColumnName("ten_nguoidung");
        });

        modelBuilder.Entity<NguonDuLieu>(entity =>
        {
            entity.HasKey(e => e.IdNguonDuLieu).HasName("PRIMARY");

            entity.ToTable("nguon_du_lieu");

            entity.Property(e => e.IdNguonDuLieu).HasColumnName("id_nguon_du_lieu");
            entity.Property(e => e.Config)
                .HasMaxLength(100)
                .HasColumnName("config");
            entity.Property(e => e.MoTa)
                .HasMaxLength(100)
                .HasColumnName("mo_ta");
            entity.Property(e => e.TenNguonDuLieu)
                .HasMaxLength(100)
                .HasColumnName("ten_nguon_du_lieu");
        });

        modelBuilder.Entity<PhienNhanDang>(entity =>
        {
            entity.HasKey(e => e.IdPhienNhanDang).HasName("PRIMARY");

            entity.ToTable("phien_nhan_dang");

            entity.HasIndex(e => e.IdNguoiDung, "phien_nhan_dang_nguoi_dung_FK");

            entity.Property(e => e.IdPhienNhanDang).HasColumnName("id_phien_nhan_dang");
            entity.Property(e => e.IdNguoiDung)
                .HasMaxLength(50)
                .HasColumnName("id_nguoi_dung");

            entity.HasOne(d => d.IdNguoiDungNavigation).WithMany(p => p.PhienNhanDangs)
                .HasForeignKey(d => d.IdNguoiDung)
                .HasConstraintName("phien_nhan_dang_nguoi_dung_FK");
        });

        modelBuilder.Entity<PhienNhanDangNhatKy>(entity =>
        {
            entity.HasKey(e => e.IdNhatKyPhien).HasName("PRIMARY");

            entity.ToTable("phien_nhan_dang_nhat_ky");

            entity.HasIndex(e => e.IdPhienNhanDang, "phien_nhan_dang_nhat_ky_phien_nhan_dang_FK");

            entity.Property(e => e.IdNhatKyPhien).HasColumnName("id_nhat_ky_phien");
            entity.Property(e => e.IdPhienNhanDang).HasColumnName("id_phien_nhan_dang");
            entity.Property(e => e.ThoiGianBatDau)
                .HasMaxLength(100)
                .HasColumnName("thoi_gian_bat_dau");
            entity.Property(e => e.ThoiGianKetThuc)
                .HasMaxLength(100)
                .HasColumnName("thoi_gian_ket_thuc");

            entity.HasOne(d => d.IdPhienNhanDangNavigation).WithMany(p => p.PhienNhanDangNhatKies)
                .HasForeignKey(d => d.IdPhienNhanDang)
                .HasConstraintName("phien_nhan_dang_nhat_ky_phien_nhan_dang_FK");
        });

        modelBuilder.Entity<Video>(entity =>
        {
            entity.HasKey(e => e.IdVideo).HasName("PRIMARY");

            entity.ToTable("video");

            entity.Property(e => e.IdVideo).HasColumnName("id_video");
            entity.Property(e => e.DuLieuVideo)
                .HasMaxLength(100)
                .HasColumnName("du_lieu_video");
        });

        modelBuilder.Entity<VideoLuuLai>(entity =>
        {
            entity.HasKey(e => e.IdVideoLuuLai).HasName("PRIMARY");

            entity.ToTable("video_luu_lai");

            entity.HasIndex(e => e.IdNguonDuLieu, "video_luu_lai_nguon_du_lieu_FK");

            entity.HasIndex(e => e.IdNhatKyPhien, "video_luu_lai_phien_nhan_dang_nhat_ky_FK");

            entity.Property(e => e.IdVideoLuuLai).HasColumnName("id_video_luu_lai");
            entity.Property(e => e.DoDai)
                .HasMaxLength(100)
                .HasColumnName("do_dai");
            entity.Property(e => e.DoPhanGiai)
                .HasMaxLength(100)
                .HasColumnName("do_phan_giai");
            entity.Property(e => e.IdNguonDuLieu).HasColumnName("id_nguon_du_lieu");
            entity.Property(e => e.IdNhatKyPhien).HasColumnName("id_nhat_ky_phien");
            entity.Property(e => e.LinkVideoMinio)
                .HasMaxLength(100)
                .HasColumnName("link_video_minio");

            entity.HasOne(d => d.IdNguonDuLieuNavigation).WithMany(p => p.VideoLuuLais)
                .HasForeignKey(d => d.IdNguonDuLieu)
                .HasConstraintName("video_luu_lai_nguon_du_lieu_FK");

            entity.HasOne(d => d.IdNhatKyPhienNavigation).WithMany(p => p.VideoLuuLais)
                .HasForeignKey(d => d.IdNhatKyPhien)
                .HasConstraintName("video_luu_lai_phien_nhan_dang_nhat_ky_FK");
        });

        OnModelCreatingPartial(modelBuilder);
    }

    partial void OnModelCreatingPartial(ModelBuilder modelBuilder);
}
