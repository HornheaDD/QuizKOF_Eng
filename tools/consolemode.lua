-- Run quizkof in home-console (AES) mode in MAME's MVS driver, no AES BIOS or UniBIOS needed.
-- Console mode adds a third MODE SELECT item (PROFILES = the character profile database, #0875-#1229),
-- drops the credit counter and changes the attract loop.
--
--   mame quizkof -bios japan -rompath "build/localized/mame;work/roms" -autoboot_script tools/consolemode.lua
--
-- How: reads of BIOS_MVS_FLAG (0x10FD82, 0 = home, 1 = arcade) return 0. The game's own code always sees 0;
-- the BIOS sees the real value for its first 300 frames, so its work-RAM self-test (which writes and reads back
-- this address) still passes.
-- Side effect: the MVS BIOS keeps its arcade NVRAM, so CREDITS still shows on some screens; harmless.

local cpu = manager.machine.devices[":maincpu"]
local mem = cpu.spaces["program"]
local frames = 0

emu.register_frame_done(function() frames = frames + 1 end)

-- keep a global reference, or the tap is garbage-collected and removed
consolemode_tap = mem:install_read_tap(0x10FD82, 0x10FD83, "consolemode", function(offset, data, mask)
  if cpu.state["PC"].value < 0x100000 or frames > 300 then
    return data & ~(0xFF00 & mask)       -- 0x10FD82 is the high byte of the word
  end
end)
