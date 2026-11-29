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
    public class PhienNhanDangNhatKiesController : ControllerBase
    {
        private readonly ObjectDetectContext _context;

        public PhienNhanDangNhatKiesController(ObjectDetectContext context)
        {
            _context = context;
        }

        // GET: api/PhienNhanDangNhatKies
        [HttpGet]
        public async Task<ActionResult<IEnumerable<PhienNhanDangNhatKy>>> GetPhienNhanDangNhatKies()
        {
            return await _context.PhienNhanDangNhatKies.ToListAsync();
        }

        // GET: api/PhienNhanDangNhatKies/5
        [HttpGet("{id}")]
        public async Task<ActionResult<PhienNhanDangNhatKy>> GetPhienNhanDangNhatKy(int id)
        {
            var phienNhanDangNhatKy = await _context.PhienNhanDangNhatKies.FindAsync(id);

            if (phienNhanDangNhatKy == null)
            {
                return NotFound();
            }

            return phienNhanDangNhatKy;
        }

        // PUT: api/PhienNhanDangNhatKies/5
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPut("{id}")]
        public async Task<IActionResult> PutPhienNhanDangNhatKy(int id, PhienNhanDangNhatKy phienNhanDangNhatKy)
        {
            if (id != phienNhanDangNhatKy.IdNhatKyPhien)
            {
                return BadRequest();
            }

            _context.Entry(phienNhanDangNhatKy).State = EntityState.Modified;

            try
            {
                await _context.SaveChangesAsync();
            }
            catch (DbUpdateConcurrencyException)
            {
                if (!PhienNhanDangNhatKyExists(id))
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

        // POST: api/PhienNhanDangNhatKies
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPost]
        public async Task<ActionResult<PhienNhanDangNhatKy>> PostPhienNhanDangNhatKy(PhienNhanDangNhatKy phienNhanDangNhatKy)
        {
            _context.PhienNhanDangNhatKies.Add(phienNhanDangNhatKy);
            await _context.SaveChangesAsync();

            return CreatedAtAction("GetPhienNhanDangNhatKy", new { id = phienNhanDangNhatKy.IdNhatKyPhien }, phienNhanDangNhatKy);
        }

        // DELETE: api/PhienNhanDangNhatKies/5
        [HttpDelete("{id}")]
        public async Task<IActionResult> DeletePhienNhanDangNhatKy(int id)
        {
            var phienNhanDangNhatKy = await _context.PhienNhanDangNhatKies.FindAsync(id);
            if (phienNhanDangNhatKy == null)
            {
                return NotFound();
            }

            _context.PhienNhanDangNhatKies.Remove(phienNhanDangNhatKy);
            await _context.SaveChangesAsync();

            return NoContent();
        }

        private bool PhienNhanDangNhatKyExists(int id)
        {
            return _context.PhienNhanDangNhatKies.Any(e => e.IdNhatKyPhien == id);
        }
    }
}
