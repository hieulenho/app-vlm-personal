using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using ObjectDetection.Api.Data;
using ObjectDetection.Api.Models;

namespace ObjectDetection.Api.Controllers
{
    [Route("api/[controller]")]
    [ApiController]
    public class KetQuaNhanDangsController : ControllerBase
    {
        private readonly ObjectDetectContext _context;

        public KetQuaNhanDangsController(ObjectDetectContext context)
        {
            _context = context;
        }

        // GET: api/KetQuaNhanDangs
        [HttpGet]
        public async Task<ActionResult<IEnumerable<KetQuaNhanDang>>> GetKetQuaNhanDangs()
        {
            return await _context.KetQuaNhanDangs.ToListAsync();
        }

        // GET: api/KetQuaNhanDangs/5
        [HttpGet("{id}")]
        public async Task<ActionResult<KetQuaNhanDang>> GetKetQuaNhanDang(int id)
        {
            var ketQuaNhanDang = await _context.KetQuaNhanDangs.FindAsync(id);

            if (ketQuaNhanDang == null)
            {
                return NotFound();
            }

            return ketQuaNhanDang;
        }

        // PUT: api/KetQuaNhanDangs/5
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPut("{id}")]
        public async Task<IActionResult> PutKetQuaNhanDang(int id, KetQuaNhanDang ketQuaNhanDang)
        {
            if (id != ketQuaNhanDang.IdKetQuaNhanDang)
            {
                return BadRequest();
            }

            _context.Entry(ketQuaNhanDang).State = EntityState.Modified;

            try
            {
                await _context.SaveChangesAsync();
            }
            catch (DbUpdateConcurrencyException)
            {
                if (!KetQuaNhanDangExists(id))
                {
                    return NotFound();
                }
                else
                {
                    throw;
                }
            }

            return NoContent();
        }

        // POST: api/KetQuaNhanDangs
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPost]
        public async Task<ActionResult<KetQuaNhanDang>> PostKetQuaNhanDang(KetQuaNhanDang ketQuaNhanDang)
        {
            _context.KetQuaNhanDangs.Add(ketQuaNhanDang);
            await _context.SaveChangesAsync();

            return CreatedAtAction("GetKetQuaNhanDang", new { id = ketQuaNhanDang.IdKetQuaNhanDang }, ketQuaNhanDang);
        }

        // DELETE: api/KetQuaNhanDangs/5
        [HttpDelete("{id}")]
        public async Task<IActionResult> DeleteKetQuaNhanDang(int id)
        {
            var ketQuaNhanDang = await _context.KetQuaNhanDangs.FindAsync(id);
            if (ketQuaNhanDang == null)
            {
                return NotFound();
            }

            _context.KetQuaNhanDangs.Remove(ketQuaNhanDang);
            await _context.SaveChangesAsync();

            return NoContent();
        }

        private bool KetQuaNhanDangExists(int id)
        {
            return _context.KetQuaNhanDangs.Any(e => e.IdKetQuaNhanDang == id);
        }
    }
}
