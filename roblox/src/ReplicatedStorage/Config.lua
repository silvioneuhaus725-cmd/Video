-- Pump a Balloon! - shared game settings
-- Change numbers here to balance the game.

local Config = {}

-- Gamepass IDs: create the passes at create.roblox.com, then paste the IDs here.
-- 0 = pass not set up yet (the button shows "Soon").
Config.GamePasses = {
	DoubleAir = { id = 0, name = "2x Air", desc = "Every pump gives double air. Forever." },
	DoubleCash = { id = 0, name = "2x Cash", desc = "All your pets earn double. Forever." },
	Lucky = { id = 0, name = "Lucky Balloon", desc = "3x luck for rare pets, Golden and Rainbow." },
	AutoPump = { id = 0, name = "Auto Pump", desc = "Pumps for you, even while you are AFK." },
}

Config.MaxHeight = 10000 -- studs
Config.PumpCooldown = 0.12 -- seconds between pumps a player can do
Config.AutoPumpInterval = 0.25
Config.StartCash = 0

-- Height you reach from the air in your balloon
function Config.HeightFromAir(air)
	if air <= 0 then
		return 0
	end
	return math.min(Config.MaxHeight, math.floor(10 * air ^ 0.6))
end

-- Upgrades bought with cash. Level 1 is the start.
Config.Upgrades = {
	PumpPower = {
		name = "Pump Power",
		desc = "Air per pump",
		values = { 1, 2, 4, 8, 15, 30, 60, 120, 250, 500, 1000, 2000, 4000 },
		costs = { 0, 50, 250, 1000, 4000, 15000, 60000, 250000, 1000000, 4000000, 15000000, 60000000, 250000000 },
	},
	BalloonSize = {
		name = "Balloon Size",
		desc = "Max air in your balloon",
		values = { 40, 150, 500, 1500, 5000, 15000, 40000, 100000, 250000, 600000 },
		costs = { 0, 100, 600, 3000, 15000, 75000, 400000, 2000000, 10000000, 50000000 },
	},
	PenSlots = {
		name = "Pen Slots",
		desc = "Pets that earn cash at once",
		values = { 3, 4, 5, 6, 7, 8, 10, 12 },
		costs = { 0, 200, 1500, 10000, 60000, 400000, 2500000, 15000000 },
	},
}
Config.UpgradeOrder = { "PumpPower", "BalloonSize", "PenSlots" }

-- Rebirth: resets cash, air and upgrades. You keep your pets.
-- Every rebirth gives +50% cash and +25% air forever.
Config.RebirthCashBonus = 0.5
Config.RebirthAirBonus = 0.25
function Config.RebirthCost(rebirths)
	return 1000000 * 8 ^ rebirths
end
function Config.CashMultiplier(rebirths)
	return 1 + Config.RebirthCashBonus * (rebirths or 0)
end
function Config.AirMultiplier(rebirths)
	return 1 + Config.RebirthAirBonus * (rebirths or 0)
end

-- Free gifts for playing (counted per visit).
-- kind "cash": seconds of your current income (at least min)
-- kind "lucky": your next flights get 3x luck
Config.Gifts = {
	{ minutes = 1, kind = "cash", seconds = 30, min = 50 },
	{ minutes = 3, kind = "lucky", flights = 2 },
	{ minutes = 5, kind = "cash", seconds = 90, min = 300 },
	{ minutes = 8, kind = "cash", seconds = 150, min = 800 },
	{ minutes = 12, kind = "lucky", flights = 5 },
	{ minutes = 15, kind = "cash", seconds = 300, min = 2500 },
	{ minutes = 20, kind = "cash", seconds = 450, min = 6000 },
	{ minutes = 30, kind = "lucky", flights = 10 },
	{ minutes = 45, kind = "cash", seconds = 900, min = 20000 },
}

-- Sky zones. You catch a pet from the highest zone you reached.
Config.Zones = {
	{ id = "Meadow", name = "Meadow", minHeight = 0, color = Color3.fromRGB(120, 220, 110) },
	{ id = "Clouds", name = "Cloud Kingdom", minHeight = 150, color = Color3.fromRGB(235, 245, 255) },
	{ id = "Storm", name = "Thunder Sky", minHeight = 500, color = Color3.fromRGB(150, 140, 255) },
	{ id = "Space", name = "Outer Space", minHeight = 1200, color = Color3.fromRGB(90, 110, 255) },
	{ id = "Moon", name = "The Moon", minHeight = 3000, color = Color3.fromRGB(220, 220, 200) },
	{ id = "Galaxy", name = "Candy Galaxy", minHeight = 6500, color = Color3.fromRGB(255, 90, 220) },
}

-- Rarities (weight = how often, mult = cash multiplier inside a zone)
Config.Rarities = {
	Common = { order = 1, color = Color3.fromRGB(200, 200, 200) },
	Rare = { order = 2, color = Color3.fromRGB(80, 170, 255) },
	Epic = { order = 3, color = Color3.fromRGB(180, 90, 255) },
	Legendary = { order = 4, color = Color3.fromRGB(255, 190, 40) },
	Secret = { order = 5, color = Color3.fromRGB(255, 60, 90) },
}

-- Pets: zone, rarity, weight (chance), cash per second, body color, ear style
Config.Pets = {
	-- Meadow
	{ id = "PuffBunny", name = "Puff Bunny", zone = "Meadow", rarity = "Common", weight = 60, cps = 1, color = Color3.fromRGB(255, 255, 255), ears = "long" },
	{ id = "Ducky", name = "Ducky", zone = "Meadow", rarity = "Common", weight = 30, cps = 2, color = Color3.fromRGB(255, 225, 60), ears = "none" },
	{ id = "BeeBuddy", name = "Bee Buddy", zone = "Meadow", rarity = "Rare", weight = 9, cps = 5, color = Color3.fromRGB(255, 200, 30), ears = "antenna" },
	{ id = "KiteFox", name = "Kite Fox", zone = "Meadow", rarity = "Epic", weight = 1, cps = 15, color = Color3.fromRGB(255, 130, 40), ears = "pointy" },
	-- Clouds
	{ id = "CloudSheep", name = "Cloud Sheep", zone = "Clouds", rarity = "Common", weight = 60, cps = 12, color = Color3.fromRGB(245, 248, 255), ears = "round" },
	{ id = "SkyKitten", name = "Sky Kitten", zone = "Clouds", rarity = "Common", weight = 30, cps = 20, color = Color3.fromRGB(150, 210, 255), ears = "pointy" },
	{ id = "RainbowBird", name = "Rainbow Bird", zone = "Clouds", rarity = "Rare", weight = 9, cps = 50, color = Color3.fromRGB(255, 100, 160), ears = "crest" },
	{ id = "AngelPup", name = "Angel Pup", zone = "Clouds", rarity = "Legendary", weight = 1, cps = 200, color = Color3.fromRGB(255, 245, 200), ears = "halo" },
	-- Storm
	{ id = "ZapPup", name = "Zap Pup", zone = "Storm", rarity = "Common", weight = 60, cps = 120, color = Color3.fromRGB(255, 240, 80), ears = "pointy" },
	{ id = "JetOwl", name = "Jet Owl", zone = "Storm", rarity = "Rare", weight = 30, cps = 220, color = Color3.fromRGB(120, 100, 200), ears = "crest" },
	{ id = "StormDrake", name = "Storm Drake", zone = "Storm", rarity = "Epic", weight = 9, cps = 600, color = Color3.fromRGB(70, 60, 140), ears = "horns" },
	{ id = "ThunderLion", name = "Thunder Lion", zone = "Storm", rarity = "Legendary", weight = 1, cps = 2500, color = Color3.fromRGB(255, 200, 50), ears = "round" },
	-- Space
	{ id = "AstroCat", name = "Astro Cat", zone = "Space", rarity = "Common", weight = 60, cps = 1500, color = Color3.fromRGB(230, 230, 240), ears = "pointy" },
	{ id = "AlienBlob", name = "Alien Blob", zone = "Space", rarity = "Rare", weight = 30, cps = 3000, color = Color3.fromRGB(120, 255, 120), ears = "antenna" },
	{ id = "CometFox", name = "Comet Fox", zone = "Space", rarity = "Epic", weight = 9, cps = 8000, color = Color3.fromRGB(80, 200, 255), ears = "pointy" },
	{ id = "SaturnSeal", name = "Saturn Seal", zone = "Space", rarity = "Legendary", weight = 1, cps = 30000, color = Color3.fromRGB(255, 180, 120), ears = "halo" },
	-- Moon
	{ id = "MoonBunny", name = "Moon Bunny", zone = "Moon", rarity = "Common", weight = 60, cps = 20000, color = Color3.fromRGB(210, 210, 190), ears = "long" },
	{ id = "CraterCrab", name = "Crater Crab", zone = "Moon", rarity = "Rare", weight = 30, cps = 40000, color = Color3.fromRGB(150, 150, 160), ears = "antenna" },
	{ id = "LunarWolf", name = "Lunar Wolf", zone = "Moon", rarity = "Epic", weight = 9, cps = 110000, color = Color3.fromRGB(110, 130, 200), ears = "pointy" },
	{ id = "StarDragon", name = "Star Dragon", zone = "Moon", rarity = "Legendary", weight = 1, cps = 400000, color = Color3.fromRGB(255, 220, 90), ears = "horns" },
	-- Galaxy
	{ id = "GummyWhale", name = "Gummy Whale", zone = "Galaxy", rarity = "Rare", weight = 70, cps = 300000, color = Color3.fromRGB(255, 120, 200), ears = "none" },
	{ id = "CottonCandyCat", name = "Cotton Candy Cat", zone = "Galaxy", rarity = "Epic", weight = 25, cps = 800000, color = Color3.fromRGB(200, 150, 255), ears = "pointy" },
	{ id = "CosmicKing", name = "Cosmic King", zone = "Galaxy", rarity = "Legendary", weight = 4.9, cps = 3000000, color = Color3.fromRGB(255, 215, 0), ears = "crown" },
	{ id = "BalloonGod", name = "Balloon God", zone = "Galaxy", rarity = "Secret", weight = 0.1, cps = 25000000, color = Color3.fromRGB(255, 50, 80), ears = "crown" },
}

-- Variants: rolled on top of every pet
Config.Variants = {
	{ id = "Normal", name = "", mult = 1, chance = 0 }, -- rest
	{ id = "Golden", name = "Golden", mult = 3, chance = 0.05 },
	{ id = "Rainbow", name = "Rainbow", mult = 10, chance = 0.01 },
}

Config.PetsById = {}
for _, pet in ipairs(Config.Pets) do
	Config.PetsById[pet.id] = pet
end

Config.ZoneIndexById = {}
for i, zone in ipairs(Config.Zones) do
	Config.ZoneIndexById[zone.id] = i
end

function Config.ZoneForHeight(height)
	local found = Config.Zones[1]
	for _, zone in ipairs(Config.Zones) do
		if height >= zone.minHeight then
			found = zone
		end
	end
	return found
end

function Config.VariantById(id)
	for _, v in ipairs(Config.Variants) do
		if v.id == id then
			return v
		end
	end
	return Config.Variants[1]
end

-- "PuffBunny:Golden" -> pet, variant
function Config.ParseKey(key)
	local petId, variantId = string.match(key, "^([^:]+):?(.*)$")
	if variantId == nil or variantId == "" then
		variantId = "Normal"
	end
	return Config.PetsById[petId], Config.VariantById(variantId)
end

function Config.PetCps(key)
	local pet, variant = Config.ParseKey(key)
	if not pet then
		return 0
	end
	return pet.cps * variant.mult
end

function Config.PetDisplayName(key)
	local pet, variant = Config.ParseKey(key)
	if not pet then
		return "?"
	end
	if variant.name ~= "" then
		return variant.name .. " " .. pet.name
	end
	return pet.name
end

local suffixes = { "", "K", "M", "B", "T", "Qa", "Qi" }
function Config.Format(n)
	n = math.floor(n or 0)
	if n < 1000 then
		return tostring(n)
	end
	local i = 1
	local v = n
	while v >= 1000 and i < #suffixes do
		v = v / 1000
		i = i + 1
	end
	if v >= 100 then
		return string.format("%d%s", math.floor(v), suffixes[i])
	end
	return string.format("%.1f%s", math.floor(v * 10) / 10, suffixes[i])
end

return Config
