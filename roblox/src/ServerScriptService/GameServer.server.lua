-- Pump a Balloon! - main server script
-- Builds the world, keeps player data, handles pumping, flights, pets, upgrades and gamepasses.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local DataStoreService = game:GetService("DataStoreService")
local MarketplaceService = game:GetService("MarketplaceService")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage:WaitForChild("Config"))
local PetBuilder = require(ReplicatedStorage:WaitForChild("PetBuilder"))

local DATA_VERSION = "PumpABalloon_v1"
local store = nil
local okStore = pcall(function()
	store = DataStoreService:GetDataStore(DATA_VERSION)
end)
if not okStore then
	store = nil
	warn("DataStore not available (enable API access in Game Settings to save in Studio)")
end

------------------------------------------------------------
-- Remotes
------------------------------------------------------------
local remotes = Instance.new("Folder")
remotes.Name = "Remotes"
local function remote(name)
	local r = Instance.new("RemoteEvent")
	r.Name = name
	r.Parent = remotes
	return r
end
local PumpEvent = remote("Pump")
local LaunchEvent = remote("Launch")
local ReachedTopEvent = remote("ReachedTop")
local BuyUpgradeEvent = remote("BuyUpgrade")
local RebirthEvent = remote("Rebirth")
local ClaimGiftEvent = remote("ClaimGift")
local StateEvent = remote("State") -- server -> client
local FlightEvent = remote("Flight") -- server -> client
local PetCaughtEvent = remote("PetCaught") -- server -> client
local NotifyEvent = remote("Notify") -- server -> client
remotes.Parent = ReplicatedStorage

------------------------------------------------------------
-- World building
------------------------------------------------------------
local rng = Random.new()

local function makePart(props)
	local p = Instance.new("Part")
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Material = Enum.Material.SmoothPlastic
	if props.Shape then
		p.Shape = props.Shape -- shape first, so the size is not changed afterwards
	end
	for k, v in pairs(props) do
		if k ~= "Parent" and k ~= "Shape" then
			p[k] = v
		end
	end
	p.Parent = props.Parent
	return p
end

local function billboard(parent, text, size, color, maxDistance, offsetY)
	local gui = Instance.new("BillboardGui")
	gui.Size = size
	gui.AlwaysOnTop = false
	gui.MaxDistance = maxDistance or 200
	gui.StudsOffset = Vector3.new(0, offsetY or 0, 0)
	gui.LightInfluence = 0
	local label = Instance.new("TextLabel")
	label.Name = "Label"
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.Text = text
	label.TextScaled = true
	label.Font = Enum.Font.FredokaOne
	label.TextColor3 = color or Color3.new(1, 1, 1)
	label.TextStrokeTransparency = 0.2
	label.Parent = gui
	gui.Parent = parent
	return gui, label
end

local world = Instance.new("Folder")
world.Name = "World"
world.Parent = workspace

-- ground
makePart({
	Name = "Ground",
	Size = Vector3.new(1400, 4, 1400),
	Position = Vector3.new(0, -2, 0),
	Color = Color3.fromRGB(110, 200, 90),
	Material = Enum.Material.Grass,
	Parent = world,
})

-- spawn island
local spawnPad = Instance.new("SpawnLocation")
spawnPad.Name = "Spawn"
spawnPad.Anchored = true
spawnPad.Size = Vector3.new(24, 1, 24)
spawnPad.Position = Vector3.new(0, 0.5, 0)
spawnPad.Color = Color3.fromRGB(255, 230, 120)
spawnPad.Material = Enum.Material.SmoothPlastic
spawnPad.TopSurface = Enum.SurfaceType.Smooth
spawnPad.Duration = 0
spawnPad.Parent = world

-- giant balloon statue in the middle
do
	local base = makePart({ Name = "StatueBase", Size = Vector3.new(16, 6, 16), Position = Vector3.new(0, 3, 30), Color = Color3.fromRGB(240, 240, 250), Parent = world })
	makePart({ Name = "StatueString", Size = Vector3.new(0.6, 30, 0.6), Position = base.Position + Vector3.new(0, 18, 0), Color = Color3.new(1, 1, 1), Parent = world })
	local big = makePart({
		Name = "StatueBalloon",
		Shape = Enum.PartType.Ball,
		Size = Vector3.new(26, 26, 26),
		Position = base.Position + Vector3.new(0, 44, 0),
		Color = Color3.fromRGB(255, 70, 110),
		Material = Enum.Material.Glass,
		Parent = world,
	})
	billboard(big, "PUMP A BALLOON!", UDim2.fromOffset(500, 120), Color3.fromRGB(255, 240, 120), 600, 20)
	billboard(base, "Pump air, fly up, catch sky pets!", UDim2.fromOffset(420, 60), Color3.new(1, 1, 1), 150, 6)
end

-- sky decoration: clouds
local sky = Instance.new("Folder")
sky.Name = "Sky"
sky.Parent = workspace

local function cloud(pos, scale, color, transparency)
	local m = Instance.new("Model")
	m.Name = "Cloud"
	for i = 1, 5 do
		makePart({
			Shape = Enum.PartType.Ball,
			Size = Vector3.new(1, 1, 1) * scale * rng:NextNumber(0.7, 1.3),
			Position = pos + Vector3.new(rng:NextNumber(-1, 1) * scale, rng:NextNumber(-0.2, 0.3) * scale, rng:NextNumber(-0.6, 0.6) * scale),
			Color = color,
			Transparency = transparency,
			CanCollide = false,
			CanQuery = false,
			CastShadow = false,
			Parent = m,
		})
	end
	m.Parent = sky
	return m
end

for _ = 1, 70 do
	local pos = Vector3.new(rng:NextNumber(-600, 600), rng:NextNumber(160, 480), rng:NextNumber(-600, 600))
	cloud(pos, rng:NextNumber(18, 40), Color3.fromRGB(255, 255, 255), 0.15)
end
for _ = 1, 45 do
	local pos = Vector3.new(rng:NextNumber(-600, 600), rng:NextNumber(520, 1150), rng:NextNumber(-600, 600))
	local c = cloud(pos, rng:NextNumber(25, 50), Color3.fromRGB(90, 85, 130), 0.2)
	if rng:NextNumber() < 0.4 then
		makePart({
			Name = "Lightning",
			Size = Vector3.new(1.5, 60, 1.5),
			CFrame = CFrame.new(pos - Vector3.new(0, 35, 0)) * CFrame.Angles(0, 0, math.rad(rng:NextNumber(-20, 20))),
			Color = Color3.fromRGB(255, 255, 140),
			Material = Enum.Material.Neon,
			CanCollide = false,
			CanQuery = false,
			Parent = c,
		})
	end
end
-- moon
makePart({
	Name = "Moon",
	Shape = Enum.PartType.Ball,
	Size = Vector3.new(500, 500, 500),
	Position = Vector3.new(0, 3400, -700),
	Color = Color3.fromRGB(225, 225, 210),
	Material = Enum.Material.Slate,
	CanCollide = false,
	Parent = sky,
})
-- floating space rocks and candy planets
for _ = 1, 30 do
	makePart({
		Name = "SpaceRock",
		Size = Vector3.new(1, 1, 1) * rng:NextNumber(10, 40),
		CFrame = CFrame.new(rng:NextNumber(-700, 700), rng:NextNumber(1300, 2900), rng:NextNumber(-700, 700)) * CFrame.Angles(rng:NextNumber(0, 6), rng:NextNumber(0, 6), 0),
		Color = Color3.fromRGB(120, 110, 130),
		Material = Enum.Material.Slate,
		CanCollide = false,
		Parent = sky,
	})
end
for i = 1, 14 do
	makePart({
		Name = "CandyPlanet",
		Shape = Enum.PartType.Ball,
		Size = Vector3.new(1, 1, 1) * rng:NextNumber(60, 180),
		Position = Vector3.new(rng:NextNumber(-900, 900), rng:NextNumber(6600, 9800), rng:NextNumber(-900, 900)),
		Color = Color3.fromHSV((i * 0.17) % 1, 0.6, 1),
		Material = Enum.Material.Neon,
		CanCollide = false,
		Parent = sky,
	})
end

------------------------------------------------------------
-- Plots
------------------------------------------------------------
local PLOT_COUNT = 8
local PLOT_RADIUS = 150
local plotsFolder = Instance.new("Folder")
plotsFolder.Name = "Plots"
plotsFolder.Parent = workspace

local plots = {} -- index -> {model, owner, center(CFrame), pen(Folder), sign(label), earnLabel}

local plotColors = {
	Color3.fromRGB(255, 120, 120), Color3.fromRGB(255, 180, 90), Color3.fromRGB(255, 230, 100), Color3.fromRGB(130, 220, 120),
	Color3.fromRGB(100, 200, 255), Color3.fromRGB(140, 140, 255), Color3.fromRGB(220, 130, 255), Color3.fromRGB(255, 140, 200),
}

for i = 1, PLOT_COUNT do
	local angle = (i - 1) / PLOT_COUNT * math.pi * 2
	local pos = Vector3.new(math.cos(angle) * PLOT_RADIUS, 0, math.sin(angle) * PLOT_RADIUS)
	-- face the middle
	local center = CFrame.lookAt(pos, Vector3.new(0, 0, 0))
	local model = Instance.new("Model")
	model.Name = "Plot" .. i
	local color = plotColors[i]

	makePart({ Name = "Floor", Size = Vector3.new(60, 1, 60), CFrame = center * CFrame.new(0, 0.5, 0), Color = color:Lerp(Color3.new(1, 1, 1), 0.55), Parent = model })
	makePart({ Name = "Border", Size = Vector3.new(62, 0.8, 62), CFrame = center * CFrame.new(0, 0.3, 0), Color = color, Parent = model })

	-- launch pad (front of plot, near the middle path)
	local pad = makePart({
		Name = "LaunchPad",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.6, 14, 14),
		CFrame = center * CFrame.new(0, 1.2, -16) * CFrame.Angles(0, 0, math.rad(90)),
		Color = Color3.fromRGB(255, 255, 255),
		Material = Enum.Material.Neon,
		Parent = model,
	})
	billboard(pad, "LAUNCH PAD", UDim2.fromOffset(200, 50), color, 120, 4)

	-- the pump
	local pumpBase = makePart({ Name = "PumpBase", Size = Vector3.new(4, 1, 4), CFrame = center * CFrame.new(-10, 1.5, -16), Color = Color3.fromRGB(60, 60, 70), Parent = model })
	makePart({
		Name = "PumpBody",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(5, 2, 2),
		CFrame = pumpBase.CFrame * CFrame.new(0, 3, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = color,
		Parent = model,
	})
	makePart({ Name = "PumpHandle", Size = Vector3.new(3, 0.5, 0.5), CFrame = pumpBase.CFrame * CFrame.new(0, 6, 0), Color = Color3.fromRGB(40, 40, 40), Parent = model })

	-- pen with a fence
	local penCenter = center * CFrame.new(0, 1, 10)
	makePart({ Name = "PenFloor", Size = Vector3.new(40, 0.2, 24), CFrame = penCenter * CFrame.new(0, 0.1, 0), Color = Color3.fromRGB(150, 220, 120), Material = Enum.Material.Grass, Parent = model })
	for _, data in ipairs({ { 0, -12, 40, 0.5 }, { 0, 12, 40, 0.5 }, { -20, 0, 0.5, 24 }, { 20, 0, 0.5, 24 } }) do
		makePart({
			Name = "Fence",
			Size = Vector3.new(data[3], 2, data[4]),
			CFrame = penCenter * CFrame.new(data[1], 1, data[2]),
			Color = Color3.fromRGB(255, 255, 255),
			Parent = model,
		})
	end

	-- owner sign
	local signPost = makePart({ Name = "Sign", Size = Vector3.new(16, 6, 1), CFrame = center * CFrame.new(0, 10, 24), Color = color, Parent = model })
	local _, signLabel = billboard(signPost, "Free plot", UDim2.fromOffset(300, 70), Color3.new(1, 1, 1), 250, 2)
	local _, earnLabel = billboard(signPost, "", UDim2.fromOffset(260, 45), Color3.fromRGB(140, 255, 140), 250, -2)

	-- floating zone signs above the plot
	for _, zone in ipairs(Config.Zones) do
		if zone.minHeight > 0 then
			local marker = makePart({
				Name = "ZoneMarker",
				Size = Vector3.new(1, 1, 1),
				CFrame = center * CFrame.new(8, zone.minHeight, -16),
				Transparency = 1,
				CanCollide = false,
				CanQuery = false,
				Parent = model,
			})
			billboard(marker, zone.name .. "  " .. zone.minHeight .. "m", UDim2.fromOffset(320, 60), zone.color, 180, 0)
		end
	end

	local pen = Instance.new("Folder")
	pen.Name = "Pen"
	pen.Parent = model
	model.Parent = plotsFolder

	plots[i] = {
		model = model,
		owner = nil,
		center = center,
		penCenter = penCenter,
		pen = pen,
		signLabel = signLabel,
		earnLabel = earnLabel,
		color = color,
	}
end

------------------------------------------------------------
-- Player data
------------------------------------------------------------
local data = {} -- player -> data table
local session = {} -- player -> runtime stuff (plot, flight, cooldowns, passes)

local function defaultData()
	return {
		cash = Config.StartCash,
		air = 0,
		upgrades = { PumpPower = 1, BalloonSize = 1, PenSlots = 1 },
		pets = {}, -- key -> count
		bestHeight = 0,
		totalPumps = 0,
		launches = 0,
		rebirths = 0,
	}
end

local function upgradeValue(d, name)
	local up = Config.Upgrades[name]
	local level = math.clamp(d.upgrades[name] or 1, 1, #up.values)
	return up.values[level]
end

local function hasPass(player, passName)
	local s = session[player]
	return s ~= nil and s.passes[passName] == true
end

local function equippedPets(d)
	local list = {}
	for key, count in pairs(d.pets) do
		if Config.ParseKey(key) then
			for _ = 1, count do
				table.insert(list, key)
			end
		end
	end
	table.sort(list, function(a, b)
		return Config.PetCps(a) > Config.PetCps(b)
	end)
	local slots = upgradeValue(d, "PenSlots")
	local result = {}
	for i = 1, math.min(slots, #list) do
		result[i] = list[i]
	end
	return result
end

local function cashPerSecond(player)
	local s = session[player]
	if not s then
		return 0
	end
	local total = 0
	for _, key in ipairs(s.equipped) do
		total = total + Config.PetCps(key)
	end
	if hasPass(player, "DoubleCash") then
		total = total * 2
	end
	return math.floor(total * Config.CashMultiplier(data[player] and data[player].rebirths))
end

local function airPerPump(player)
	local d = data[player]
	local power = upgradeValue(d, "PumpPower")
	if hasPass(player, "DoubleAir") then
		power = power * 2
	end
	return math.max(1, math.floor(power * Config.AirMultiplier(d.rebirths)))
end

local function sendState(player)
	local d = data[player]
	local s = session[player]
	if not d or not s then
		return
	end
	local claimedList = {}
	for index in pairs(s.giftsClaimed) do
		table.insert(claimedList, index)
	end
	StateEvent:FireClient(player, {
		cash = d.cash,
		air = d.air,
		maxAir = upgradeValue(d, "BalloonSize"),
		pumpPower = airPerPump(player),
		rebirths = d.rebirths or 0,
		playSeconds = os.clock() - s.joinTime,
		giftsClaimed = claimedList, -- plain list, sparse tables do not survive remotes
		luckyFlights = s.luckyFlights,
		upgrades = d.upgrades,
		pets = d.pets,
		equipped = s.equipped,
		cps = cashPerSecond(player),
		passes = s.passes,
		bestHeight = d.bestHeight,
		flying = s.flight ~= nil,
		plotIndex = s.plotIndex,
	})
	local ls = player:FindFirstChild("leaderstats")
	if ls then
		ls.Cash.Value = d.cash
		ls.Best.Value = d.bestHeight
	end
end

------------------------------------------------------------
-- Balloon on the character
------------------------------------------------------------
local function updateBalloon(player)
	local d = data[player]
	local s = session[player]
	local char = player.Character
	if not d or not s or not char then
		return
	end
	local root = char:FindFirstChild("HumanoidRootPart")
	if not root then
		return
	end
	local balloon = char:FindFirstChild("PlayerBalloon")
	if not balloon then
		balloon = Instance.new("Part")
		balloon.Name = "PlayerBalloon"
		balloon.Shape = Enum.PartType.Ball
		balloon.Material = Enum.Material.Glass
		balloon.Color = s.balloonColor
		balloon.Transparency = 0.05
		balloon.CanCollide = false
		balloon.CanQuery = false
		balloon.CanTouch = false
		balloon.Massless = true
		balloon.CastShadow = false
		local weld = Instance.new("Weld")
		weld.Name = "BalloonWeld"
		weld.Part0 = root
		weld.Part1 = balloon
		weld.Parent = balloon
		local str = Instance.new("Part")
		str.Name = "BalloonString"
		str.Size = Vector3.new(0.08, 1, 0.08)
		str.Color = Color3.new(1, 1, 1)
		str.CanCollide = false
		str.CanQuery = false
		str.CanTouch = false
		str.Massless = true
		local w2 = Instance.new("Weld")
		w2.Name = "StringWeld"
		w2.Part0 = root
		w2.Part1 = str
		w2.Parent = str
		str.Parent = balloon
		balloon.Parent = char
	end
	local fill = 0
	local maxAir = upgradeValue(d, "BalloonSize")
	if s.flight then
		fill = 1
	elseif maxAir > 0 then
		fill = math.clamp(d.air / maxAir, 0, 1)
	end
	local size = 0.8 + fill * 6.5
	if s.flight then
		size = 7 + math.min(s.flight.height / 400, 8)
	end
	balloon.Size = Vector3.new(size, size * 1.12, size)
	local lift = 3 + size * 0.6
	balloon.BalloonWeld.C0 = CFrame.new(1.5, lift, 0)
	local str = balloon:FindFirstChild("BalloonString")
	if str then
		str.Size = Vector3.new(0.08, lift - size * 0.5, 0.08)
		str.StringWeld.C0 = CFrame.new(1.5, (lift - size * 0.5) / 2, 0)
	end
end

------------------------------------------------------------
-- Pen display
------------------------------------------------------------
local function refreshPen(player)
	local s = session[player]
	if not s or not s.plotIndex then
		return
	end
	local plot = plots[s.plotIndex]
	plot.pen:ClearAllChildren()
	for i, key in ipairs(s.equipped) do
		local col = (i - 1) % 6
		local row = math.floor((i - 1) / 6)
		local model = PetBuilder.Build(key, 1)
		local cf = plot.penCenter * CFrame.new(-15 + col * 6, 1.9, -6 + row * 6)
		PetBuilder.PlaceAt(model, cf)
		model:SetAttribute("Pet", true)
		model.Parent = plot.pen
	end
	plot.earnLabel.Text = "$" .. Config.Format(cashPerSecond(player)) .. " / sec"
end

local function petsChanged(player)
	local d = data[player]
	local s = session[player]
	if not d or not s then
		return
	end
	s.equipped = equippedPets(d)
	refreshPen(player)
	sendState(player)
end

------------------------------------------------------------
-- Gamepasses
------------------------------------------------------------
local function checkPasses(player)
	local s = session[player]
	for passName, pass in pairs(Config.GamePasses) do
		if pass.id ~= 0 then
			local ok, owns = pcall(function()
				return MarketplaceService:UserOwnsGamePassAsync(player.UserId, pass.id)
			end)
			if ok and owns then
				s.passes[passName] = true
			end
		end
	end
end

MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(player, passId, purchased)
	if not purchased or not session[player] then
		return
	end
	for passName, pass in pairs(Config.GamePasses) do
		if pass.id == passId then
			session[player].passes[passName] = true
			NotifyEvent:FireClient(player, "Thanks! " .. pass.name .. " is now active!")
		end
	end
	petsChanged(player)
end)

------------------------------------------------------------
-- Join / leave / save
------------------------------------------------------------
local function loadData(player)
	local d = defaultData()
	if store then
		local ok, saved = pcall(function()
			return store:GetAsync("player_" .. player.UserId)
		end)
		if ok and type(saved) == "table" then
			for k, v in pairs(saved) do
				d[k] = v
			end
			d.upgrades = d.upgrades or {}
			for name in pairs(Config.Upgrades) do
				d.upgrades[name] = d.upgrades[name] or 1
			end
			d.pets = d.pets or {}
		elseif not ok then
			warn("Could not load data for " .. player.Name)
		end
	end
	return d
end

local function saveData(player)
	local d = data[player]
	if not d or not store then
		return
	end
	local ok, err = pcall(function()
		store:SetAsync("player_" .. player.UserId, d)
	end)
	if not ok then
		warn("Save failed for " .. player.Name .. ": " .. tostring(err))
	end
end

local function plotSpawnCFrame(plotIndex)
	local plot = plots[plotIndex]
	return plot.center * CFrame.new(0, 4, -6) * CFrame.Angles(0, math.pi, 0)
end

local function onCharacter(player, char)
	local s = session[player]
	if not s then
		return
	end
	local root = char:WaitForChild("HumanoidRootPart", 10)
	if not root then
		return
	end
	task.wait(0.1)
	if s.plotIndex then
		char:PivotTo(plotSpawnCFrame(s.plotIndex))
	end
	updateBalloon(player)
end

local function onPlayerAdded(player)
	local ls = Instance.new("Folder")
	ls.Name = "leaderstats"
	local cash = Instance.new("NumberValue")
	cash.Name = "Cash"
	cash.Parent = ls
	local best = Instance.new("IntValue")
	best.Name = "Best"
	best.Parent = ls
	ls.Parent = player

	local plotIndex = nil
	for i, plot in ipairs(plots) do
		if plot.owner == nil then
			plot.owner = player
			plotIndex = i
			plot.signLabel.Text = player.DisplayName .. "'s Sky Farm"
			break
		end
	end

	session[player] = {
		plotIndex = plotIndex,
		passes = {},
		equipped = {},
		lastPump = 0,
		flight = nil,
		balloonColor = Color3.fromHSV(rng:NextNumber(), 0.75, 1),
		joinTime = os.clock(),
		giftsClaimed = {},
		luckyFlights = 0,
	}
	data[player] = loadData(player)
	checkPasses(player)
	petsChanged(player)

	player.CharacterAdded:Connect(function(char)
		onCharacter(player, char)
	end)
	if player.Character then
		task.spawn(onCharacter, player, player.Character)
	end
end

local function onPlayerRemoving(player)
	saveData(player)
	local s = session[player]
	if s and s.plotIndex then
		local plot = plots[s.plotIndex]
		plot.owner = nil
		plot.signLabel.Text = "Free plot"
		plot.earnLabel.Text = ""
		plot.pen:ClearAllChildren()
	end
	data[player] = nil
	session[player] = nil
end

Players.PlayerAdded:Connect(onPlayerAdded)
Players.PlayerRemoving:Connect(onPlayerRemoving)
for _, p in ipairs(Players:GetPlayers()) do
	task.spawn(onPlayerAdded, p)
end

game:BindToClose(function()
	for _, p in ipairs(Players:GetPlayers()) do
		saveData(p)
	end
	if not RunService:IsStudio() then
		task.wait(2)
	end
end)

------------------------------------------------------------
-- Pumping
------------------------------------------------------------
local function doPump(player)
	local d = data[player]
	local s = session[player]
	if not d or not s or s.flight then
		return
	end
	local maxAir = upgradeValue(d, "BalloonSize")
	if d.air >= maxAir then
		return
	end
	d.air = math.min(maxAir, d.air + airPerPump(player))
	d.totalPumps = (d.totalPumps or 0) + 1
	updateBalloon(player)
	sendState(player)
end

PumpEvent.OnServerEvent:Connect(function(player)
	local s = session[player]
	if not s then
		return
	end
	local now = os.clock()
	if now - s.lastPump < Config.PumpCooldown then
		return
	end
	s.lastPump = now
	doPump(player)
end)

------------------------------------------------------------
-- Flights and catching pets
------------------------------------------------------------
local function rollPet(player, height)
	local zone = Config.ZoneForHeight(height)
	local zoneIndex = Config.ZoneIndexById[zone.id]
	local nextZone = Config.Zones[zoneIndex + 1]
	-- flying higher inside a zone gives more luck
	local luck = 1
	if nextZone then
		luck = 1 + 2 * math.clamp((height - zone.minHeight) / (nextZone.minHeight - zone.minHeight), 0, 1)
	else
		luck = 1 + 2 * math.clamp((height - zone.minHeight) / (Config.MaxHeight - zone.minHeight), 0, 1)
	end
	if hasPass(player, "Lucky") then
		luck = luck * 3
	end
	local s = session[player]
	local giftLuck = 1
	if s and s.luckyFlights > 0 then
		s.luckyFlights = s.luckyFlights - 1
		giftLuck = 3
		luck = luck * giftLuck
	end

	local candidates = {}
	local total = 0
	for _, pet in ipairs(Config.Pets) do
		if pet.zone == zone.id then
			local w = pet.weight
			if Config.Rarities[pet.rarity].order > 1 then
				w = w * luck
			end
			total = total + w
			table.insert(candidates, { pet = pet, w = w })
		end
	end
	local roll = rng:NextNumber() * total
	local chosen = candidates[#candidates].pet
	for _, c in ipairs(candidates) do
		roll = roll - c.w
		if roll <= 0 then
			chosen = c.pet
			break
		end
	end

	local variant = "Normal"
	local vr = rng:NextNumber()
	local variantLuck = (hasPass(player, "Lucky") and 3 or 1) * giftLuck
	if vr < Config.VariantById("Rainbow").chance * variantLuck then
		variant = "Rainbow"
	elseif vr < (Config.VariantById("Rainbow").chance + Config.VariantById("Golden").chance) * variantLuck then
		variant = "Golden"
	end

	if variant == "Normal" then
		return chosen.id, zone
	end
	return chosen.id .. ":" .. variant, zone
end

local function finishFlight(player)
	local d = data[player]
	local s = session[player]
	if not d or not s or not s.flight then
		return
	end
	local flight = s.flight
	if flight.done then
		return
	end
	flight.done = true

	local key, zone = rollPet(player, flight.height)
	local isNew = d.pets[key] == nil
	d.pets[key] = (d.pets[key] or 0) + 1
	if flight.height > d.bestHeight then
		d.bestHeight = flight.height
	end
	PetCaughtEvent:FireClient(player, { key = key, zone = zone.id, height = flight.height, isNew = isNew })

	local pet = Config.ParseKey(key)
	if pet and (Config.Rarities[pet.rarity].order >= 4 or string.find(key, ":")) then
		for _, other in ipairs(Players:GetPlayers()) do
			if other ~= player then
				NotifyEvent:FireClient(other, player.DisplayName .. " caught a " .. Config.PetDisplayName(key) .. "!")
			end
		end
	end

	task.delay(2.5, function()
		if session[player] ~= s then
			return
		end
		s.flight = nil
		local char = player.Character
		if char and s.plotIndex then
			char:PivotTo(plotSpawnCFrame(s.plotIndex))
		end
		updateBalloon(player)
		petsChanged(player)
	end)
end

LaunchEvent.OnServerEvent:Connect(function(player)
	local d = data[player]
	local s = session[player]
	if not d or not s or s.flight or not s.plotIndex then
		return
	end
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	local humanoid = char and char:FindFirstChildOfClass("Humanoid")
	if not root or not humanoid or humanoid.Health <= 0 then
		return
	end
	if d.air <= 0 then
		NotifyEvent:FireClient(player, "Pump some air first!")
		return
	end
	local plot = plots[s.plotIndex]
	local flat = Vector3.new(root.Position.X, 0, root.Position.Z)
	local plotFlat = Vector3.new(plot.center.Position.X, 0, plot.center.Position.Z)
	if (flat - plotFlat).Magnitude > 45 then
		NotifyEvent:FireClient(player, "Go back to your plot to launch!")
		return
	end

	local height = Config.HeightFromAir(d.air)
	d.air = 0
	d.launches = (d.launches or 0) + 1
	local speed = 30 + height / 6
	local duration = math.max(2, height / speed)
	local launchCF = plot.center * CFrame.new(0, 3, -16)
	s.flight = { height = height, start = os.clock(), duration = duration, done = false }
	updateBalloon(player)
	sendState(player)
	FlightEvent:FireClient(player, { height = height, duration = duration, origin = launchCF })

	-- safety: finish even if the client never reports back
	local thisFlight = s.flight
	task.delay(duration + 6, function()
		if session[player] == s and s.flight == thisFlight then
			finishFlight(player)
		end
	end)
end)

ReachedTopEvent.OnServerEvent:Connect(function(player)
	local s = session[player]
	if not s or not s.flight then
		return
	end
	if os.clock() - s.flight.start < s.flight.duration * 0.7 then
		return -- too early, ignore
	end
	finishFlight(player)
end)

------------------------------------------------------------
-- Upgrades
------------------------------------------------------------
BuyUpgradeEvent.OnServerEvent:Connect(function(player, name)
	local d = data[player]
	if not d or type(name) ~= "string" then
		return
	end
	local up = Config.Upgrades[name]
	if not up then
		return
	end
	local level = d.upgrades[name] or 1
	if level >= #up.values then
		NotifyEvent:FireClient(player, up.name .. " is maxed!")
		return
	end
	local cost = up.costs[level + 1]
	if d.cash < cost then
		NotifyEvent:FireClient(player, "Not enough cash!")
		return
	end
	d.cash = d.cash - cost
	d.upgrades[name] = level + 1
	updateBalloon(player)
	petsChanged(player)
end)

------------------------------------------------------------
-- Rebirth
------------------------------------------------------------
RebirthEvent.OnServerEvent:Connect(function(player)
	local d = data[player]
	local s = session[player]
	if not d or not s or s.flight then
		return
	end
	local cost = Config.RebirthCost(d.rebirths or 0)
	if d.cash < cost then
		NotifyEvent:FireClient(player, "You need $" .. Config.Format(cost) .. " to rebirth!")
		return
	end
	d.cash = 0
	d.air = 0
	for name in pairs(Config.Upgrades) do
		d.upgrades[name] = 1
	end
	d.rebirths = (d.rebirths or 0) + 1
	updateBalloon(player)
	petsChanged(player)
	for _, other in ipairs(Players:GetPlayers()) do
		NotifyEvent:FireClient(other, player.DisplayName .. " reached Rebirth " .. d.rebirths .. "!")
	end
end)

------------------------------------------------------------
-- Free gifts
------------------------------------------------------------
ClaimGiftEvent.OnServerEvent:Connect(function(player, index)
	local d = data[player]
	local s = session[player]
	if not d or not s or type(index) ~= "number" then
		return
	end
	local gift = Config.Gifts[index]
	if not gift or s.giftsClaimed[index] then
		return
	end
	if os.clock() - s.joinTime < gift.minutes * 60 - 1 then
		return
	end
	s.giftsClaimed[index] = true
	if gift.kind == "cash" then
		local amount = math.max(gift.min, cashPerSecond(player) * gift.seconds)
		d.cash = d.cash + amount
		NotifyEvent:FireClient(player, "Gift: +$" .. Config.Format(amount) .. "!")
	elseif gift.kind == "lucky" then
		s.luckyFlights = s.luckyFlights + gift.flights
		NotifyEvent:FireClient(player, "Gift: 3x luck for your next " .. gift.flights .. " flights!")
	end
	sendState(player)
end)

------------------------------------------------------------
-- Income loop, auto pump, autosave
------------------------------------------------------------
task.spawn(function()
	while true do
		task.wait(1)
		for player, d in pairs(data) do
			local cps = cashPerSecond(player)
			if cps > 0 then
				d.cash = d.cash + cps
				sendState(player)
			end
		end
	end
end)

task.spawn(function()
	while true do
		task.wait(Config.AutoPumpInterval)
		for player in pairs(data) do
			if hasPass(player, "AutoPump") then
				doPump(player)
			end
		end
	end
end)

task.spawn(function()
	while true do
		task.wait(90)
		for player in pairs(data) do
			task.spawn(saveData, player)
		end
	end
end)
