-- Pump a Balloon! - client: UI, pumping, flight, sky colors, pet reveal

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local TweenService = game:GetService("TweenService")
local Lighting = game:GetService("Lighting")
local MarketplaceService = game:GetService("MarketplaceService")
local SoundService = game:GetService("SoundService")

local player = Players.LocalPlayer
local Config = require(ReplicatedStorage:WaitForChild("Config"))
local PetBuilder = require(ReplicatedStorage:WaitForChild("PetBuilder"))
local Remotes = ReplicatedStorage:WaitForChild("Remotes")

local state = nil
local flight = nil -- {height, duration, origin, t, reported, topTime, sawServerFlying}

------------------------------------------------------------
-- Sounds (built-in Roblox sounds, no upload needed)
------------------------------------------------------------
local function makeSound(id, volume)
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Volume = volume or 0.5
	s.Parent = SoundService
	return s
end
local pumpSound = makeSound("rbxasset://sounds/button.wav", 0.35)
local launchSound = makeSound("rbxasset://sounds/swoosh.wav", 0.8)
local catchSound = makeSound("rbxasset://sounds/electronicpingshort.wav", 0.7)

------------------------------------------------------------
-- UI helpers
------------------------------------------------------------
local FONT = Enum.Font.FredokaOne

local function corner(parent, radius)
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, radius or 12)
	c.Parent = parent
	return c
end

local function stroke(parent, thickness, color)
	local s = Instance.new("UIStroke")
	s.Thickness = thickness or 3
	s.Color = color or Color3.fromRGB(30, 30, 50)
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	s.Parent = parent
	return s
end

local function label(parent, props)
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.Font = FONT
	l.TextScaled = true
	l.TextColor3 = Color3.new(1, 1, 1)
	l.TextStrokeTransparency = 0.3
	for k, v in pairs(props) do
		l[k] = v
	end
	l.Parent = parent
	return l
end

local function button(parent, props, color)
	local b = Instance.new("TextButton")
	b.Font = FONT
	b.TextScaled = true
	b.TextColor3 = Color3.new(1, 1, 1)
	b.TextStrokeTransparency = 0.3
	b.AutoButtonColor = true
	b.BackgroundColor3 = color or Color3.fromRGB(80, 200, 120)
	for k, v in pairs(props) do
		b[k] = v
	end
	corner(b, 14)
	stroke(b, 3)
	local pad = Instance.new("UIPadding")
	pad.PaddingTop = UDim.new(0.12, 0)
	pad.PaddingBottom = UDim.new(0.12, 0)
	pad.PaddingLeft = UDim.new(0.06, 0)
	pad.PaddingRight = UDim.new(0.06, 0)
	pad.Parent = b
	b.Parent = parent
	return b
end

local function pop(guiObject)
	local scale = guiObject:FindFirstChildOfClass("UIScale")
	if not scale then
		scale = Instance.new("UIScale")
		scale.Parent = guiObject
	end
	local base = guiObject:GetAttribute("BaseScale") or 1
	scale.Scale = base * 1.12
	TweenService:Create(scale, TweenInfo.new(0.15, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = base }):Play()
end

-- make big UI pieces smaller on small screens (phones)
local scaledObjects = {}
local function screenScale()
	local cam = workspace.CurrentCamera
	local size = cam and cam.ViewportSize or Vector2.new(1280, 720)
	return math.clamp(math.min(size.X / 1100, size.Y / 700), 0.55, 1)
end
local function autoScale(guiObject)
	local scale = Instance.new("UIScale")
	scale.Parent = guiObject
	local s = screenScale()
	scale.Scale = s
	guiObject:SetAttribute("BaseScale", s)
	table.insert(scaledObjects, guiObject)
end
local function rescaleAll()
	local s = screenScale()
	for _, obj in ipairs(scaledObjects) do
		obj:SetAttribute("BaseScale", s)
		local scale = obj:FindFirstChildOfClass("UIScale")
		if scale then
			scale.Scale = s
		end
	end
end

------------------------------------------------------------
-- Main screen
------------------------------------------------------------
local gui = Instance.new("ScreenGui")
gui.Name = "BalloonUI"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = false
gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
gui.Parent = player:WaitForChild("PlayerGui")

-- cash (top middle)
local cashFrame = Instance.new("Frame")
cashFrame.Size = UDim2.new(0, 260, 0, 64)
cashFrame.AnchorPoint = Vector2.new(0.5, 0)
cashFrame.Position = UDim2.new(0.5, 0, 0, 8)
cashFrame.BackgroundColor3 = Color3.fromRGB(40, 170, 80)
cashFrame.Parent = gui
corner(cashFrame, 16)
stroke(cashFrame, 3)
local cashLabel = label(cashFrame, { Size = UDim2.new(1, -10, 0.65, 0), Position = UDim2.new(0, 5, 0, 2), Text = "$0" })
local cpsLabel = label(cashFrame, { Size = UDim2.new(1, -10, 0.32, 0), Position = UDim2.new(0, 5, 0.66, -2), Text = "+$0/s", TextColor3 = Color3.fromRGB(210, 255, 210) })

-- bottom: air bar + pump + launch
local bottom = Instance.new("Frame")
bottom.Size = UDim2.new(0, 520, 0, 150)
bottom.AnchorPoint = Vector2.new(0.5, 1)
bottom.Position = UDim2.new(0.5, 0, 1, -10)
bottom.BackgroundTransparency = 1
bottom.Parent = gui

local airBack = Instance.new("Frame")
airBack.Size = UDim2.new(1, 0, 0, 40)
airBack.BackgroundColor3 = Color3.fromRGB(40, 40, 60)
airBack.Parent = bottom
corner(airBack, 14)
stroke(airBack, 3)
local airFill = Instance.new("Frame")
airFill.Size = UDim2.new(0, 0, 1, 0)
airFill.BackgroundColor3 = Color3.fromRGB(100, 200, 255)
airFill.Parent = airBack
corner(airFill, 14)
local airLabel = label(airBack, { Size = UDim2.new(1, -16, 0.8, 0), Position = UDim2.new(0, 8, 0.1, 0), Text = "Air 0 / 40", ZIndex = 2 })

local pumpButton = button(bottom, { Size = UDim2.new(0.55, -6, 0, 96), Position = UDim2.new(0, 0, 0, 52), Text = "PUMP!" }, Color3.fromRGB(80, 210, 110))
local launchButton = button(bottom, { Size = UDim2.new(0.45, -6, 0, 96), Position = UDim2.new(0.55, 6, 0, 52), Text = "LAUNCH" }, Color3.fromRGB(255, 140, 50))

-- left menu
local menu = Instance.new("Frame")
menu.Size = UDim2.new(0, 110, 0, 410)
menu.AnchorPoint = Vector2.new(0, 0.5)
menu.Position = UDim2.new(0, 10, 0.5, 0)
menu.BackgroundTransparency = 1
menu.Parent = gui
local list = Instance.new("UIListLayout")
list.Padding = UDim.new(0, 10)
list.Parent = menu
local shopButton = button(menu, { Size = UDim2.new(1, 0, 0, 70), Text = "SHOP" }, Color3.fromRGB(80, 160, 255))
local petsButton = button(menu, { Size = UDim2.new(1, 0, 0, 70), Text = "PETS" }, Color3.fromRGB(255, 120, 190))
local passButton = button(menu, { Size = UDim2.new(1, 0, 0, 70), Text = "PASSES" }, Color3.fromRGB(255, 200, 40))
local giftButton = button(menu, { Size = UDim2.new(1, 0, 0, 70), Text = "GIFTS" }, Color3.fromRGB(255, 90, 90))
local rebirthButton = button(menu, { Size = UDim2.new(1, 0, 0, 70), Text = "REBIRTH" }, Color3.fromRGB(170, 90, 255))

-- height meter (shown while flying)
local heightLabel = label(gui, { Size = UDim2.new(0, 400, 0, 80), Position = UDim2.new(0.5, -200, 0, 90), Text = "", Visible = false })
local zoneLabel = label(gui, { Size = UDim2.new(0, 400, 0, 40), Position = UDim2.new(0.5, -200, 0, 168), Text = "", Visible = false })

-- notifications
local toastHolder = Instance.new("Frame")
toastHolder.Size = UDim2.new(0, 420, 0, 200)
toastHolder.AnchorPoint = Vector2.new(1, 0)
toastHolder.Position = UDim2.new(1, -10, 0, 10)
toastHolder.BackgroundTransparency = 1
toastHolder.Parent = gui
local toastList = Instance.new("UIListLayout")
toastList.Padding = UDim.new(0, 6)
toastList.HorizontalAlignment = Enum.HorizontalAlignment.Right
toastList.Parent = toastHolder

local function toast(text, color)
	local f = Instance.new("Frame")
	f.Size = UDim2.new(1, 0, 0, 40)
	f.BackgroundColor3 = color or Color3.fromRGB(50, 50, 80)
	f.BackgroundTransparency = 0.1
	f.Parent = toastHolder
	corner(f, 10)
	label(f, { Size = UDim2.new(1, -16, 0.8, 0), Position = UDim2.new(0, 8, 0.1, 0), Text = text })
	task.delay(3.5, function()
		f:Destroy()
	end)
end

------------------------------------------------------------
-- Panels (shop, pets, passes)
------------------------------------------------------------
local panels = {}

local function makePanel(title, color)
	local panel = Instance.new("Frame")
	panel.Size = UDim2.new(0, 560, 0, 420)
	panel.AnchorPoint = Vector2.new(0.5, 0.5)
	panel.Position = UDim2.new(0.5, 0, 0.5, -10)
	panel.BackgroundColor3 = Color3.fromRGB(245, 245, 255)
	panel.Visible = false
	panel.Parent = gui
	corner(panel, 20)
	stroke(panel, 4)
	local header = Instance.new("Frame")
	header.Size = UDim2.new(1, 0, 0, 56)
	header.BackgroundColor3 = color
	header.Parent = panel
	corner(header, 20)
	label(header, { Size = UDim2.new(1, -80, 0.8, 0), Position = UDim2.new(0, 16, 0.1, 0), Text = title, TextXAlignment = Enum.TextXAlignment.Left })
	local close = button(header, { Size = UDim2.new(0, 48, 0, 44), Position = UDim2.new(1, -56, 0, 6), Text = "X" }, Color3.fromRGB(240, 70, 70))
	close.Activated:Connect(function()
		panel.Visible = false
	end)
	local content = Instance.new("ScrollingFrame")
	content.Name = "Content"
	content.Size = UDim2.new(1, -24, 1, -72)
	content.Position = UDim2.new(0, 12, 0, 64)
	content.BackgroundTransparency = 1
	content.BorderSizePixel = 0
	content.ScrollBarThickness = 8
	content.AutomaticCanvasSize = Enum.AutomaticSize.Y
	content.CanvasSize = UDim2.new()
	content.Parent = panel
	table.insert(panels, panel)
	autoScale(panel)
	return panel, content
end

local function togglePanel(panel)
	local show = not panel.Visible
	for _, p in ipairs(panels) do
		p.Visible = false
	end
	panel.Visible = show
	if show then
		pop(panel)
	end
end

-- SHOP
local shopPanel, shopContent = makePanel("Upgrades", Color3.fromRGB(80, 160, 255))
local shopLayout = Instance.new("UIListLayout")
shopLayout.Padding = UDim.new(0, 10)
shopLayout.Parent = shopContent
local shopRows = {}
for _, name in ipairs(Config.UpgradeOrder) do
	local up = Config.Upgrades[name]
	local row = Instance.new("Frame")
	row.Size = UDim2.new(1, -12, 0, 90)
	row.BackgroundColor3 = Color3.fromRGB(225, 230, 250)
	row.Parent = shopContent
	corner(row, 14)
	local title = label(row, { Size = UDim2.new(0.6, 0, 0.42, 0), Position = UDim2.new(0, 12, 0, 6), Text = up.name, TextColor3 = Color3.fromRGB(40, 40, 70), TextStrokeTransparency = 1, TextXAlignment = Enum.TextXAlignment.Left })
	local info = label(row, { Size = UDim2.new(0.6, 0, 0.36, 0), Position = UDim2.new(0, 12, 0.5, 0), Text = "", TextColor3 = Color3.fromRGB(80, 80, 120), TextStrokeTransparency = 1, TextXAlignment = Enum.TextXAlignment.Left })
	local buy = button(row, { Size = UDim2.new(0.36, 0, 0, 64), Position = UDim2.new(0.62, 0, 0, 13), Text = "" }, Color3.fromRGB(80, 200, 110))
	buy.Activated:Connect(function()
		Remotes.BuyUpgrade:FireServer(name)
		pop(buy)
	end)
	shopRows[name] = { title = title, info = info, buy = buy }
end

-- PETS
local petsPanel, petsContent = makePanel("Your Sky Pets", Color3.fromRGB(255, 120, 190))
local petsGrid = Instance.new("UIGridLayout")
petsGrid.CellSize = UDim2.new(0, 120, 0, 140)
petsGrid.CellPadding = UDim2.new(0, 10, 0, 10)
petsGrid.SortOrder = Enum.SortOrder.LayoutOrder
petsGrid.Parent = petsContent

-- PASSES
local passPanel, passContent = makePanel("Gamepasses", Color3.fromRGB(255, 200, 40))
local passLayout = Instance.new("UIListLayout")
passLayout.Padding = UDim.new(0, 10)
passLayout.Parent = passContent
local passRows = {}
for passName, pass in pairs(Config.GamePasses) do
	local row = Instance.new("Frame")
	row.Size = UDim2.new(1, -12, 0, 84)
	row.BackgroundColor3 = Color3.fromRGB(255, 245, 210)
	row.Parent = passContent
	corner(row, 14)
	label(row, { Size = UDim2.new(0.62, 0, 0.45, 0), Position = UDim2.new(0, 12, 0, 6), Text = pass.name, TextColor3 = Color3.fromRGB(90, 60, 0), TextStrokeTransparency = 1, TextXAlignment = Enum.TextXAlignment.Left })
	label(row, { Size = UDim2.new(0.62, 0, 0.34, 0), Position = UDim2.new(0, 12, 0.52, 0), Text = pass.desc, TextColor3 = Color3.fromRGB(120, 90, 30), TextStrokeTransparency = 1, TextXAlignment = Enum.TextXAlignment.Left })
	local buy = button(row, { Size = UDim2.new(0.33, 0, 0, 60), Position = UDim2.new(0.65, 0, 0, 12), Text = pass.id == 0 and "Soon" or "BUY" }, Color3.fromRGB(80, 200, 110))
	buy.Activated:Connect(function()
		if pass.id ~= 0 and not (state and state.passes[passName]) then
			MarketplaceService:PromptGamePassPurchase(player, pass.id)
		end
	end)
	passRows[passName] = buy
	if pass.id ~= 0 then
		task.spawn(function()
			local ok, info = pcall(function()
				return MarketplaceService:GetProductInfo(pass.id, Enum.InfoType.GamePass)
			end)
			if ok and info and info.PriceInRobux and not (state and state.passes[passName]) then
				buy.Text = "R$ " .. info.PriceInRobux
			end
		end)
	end
end

-- GIFTS
local giftPanel, giftContent = makePanel("Free Gifts", Color3.fromRGB(255, 90, 90))
local giftGrid = Instance.new("UIGridLayout")
giftGrid.CellSize = UDim2.new(0, 160, 0, 120)
giftGrid.CellPadding = UDim2.new(0, 10, 0, 10)
giftGrid.SortOrder = Enum.SortOrder.LayoutOrder
giftGrid.Parent = giftContent
local giftTiles = {}
for i, gift in ipairs(Config.Gifts) do
	local tile = Instance.new("Frame")
	tile.LayoutOrder = i
	tile.BackgroundColor3 = gift.kind == "lucky" and Color3.fromRGB(200, 170, 255) or Color3.fromRGB(190, 240, 190)
	tile.Parent = giftContent
	corner(tile, 14)
	local text = gift.kind == "lucky" and ("3x Luck\n" .. gift.flights .. " flights") or "Cash"
	label(tile, { Size = UDim2.new(1, -10, 0, 54), Position = UDim2.new(0, 5, 0, 4), Text = text, TextColor3 = Color3.fromRGB(40, 40, 70), TextStrokeTransparency = 1 })
	local claim = button(tile, { Size = UDim2.new(1, -16, 0, 50), Position = UDim2.new(0, 8, 0, 62), Text = "" }, Color3.fromRGB(150, 150, 160))
	claim.Activated:Connect(function()
		Remotes.ClaimGift:FireServer(i)
		pop(claim)
	end)
	giftTiles[i] = claim
end

-- REBIRTH
local rebirthPanel, rebirthContent = makePanel("Rebirth", Color3.fromRGB(170, 90, 255))
local rebirthInfo = label(rebirthContent, {
	Size = UDim2.new(1, -12, 0, 170),
	Text = "",
	TextColor3 = Color3.fromRGB(50, 40, 80),
	TextStrokeTransparency = 1,
})
local rebirthDo = button(rebirthContent, { Size = UDim2.new(0.6, 0, 0, 80), Position = UDim2.new(0.2, 0, 0, 190), Text = "REBIRTH" }, Color3.fromRGB(170, 90, 255))
rebirthDo.Activated:Connect(function()
	Remotes.Rebirth:FireServer()
	pop(rebirthDo)
end)

giftButton.Activated:Connect(function()
	togglePanel(giftPanel)
end)
rebirthButton.Activated:Connect(function()
	togglePanel(rebirthPanel)
end)

shopButton.Activated:Connect(function()
	togglePanel(shopPanel)
end)
petsButton.Activated:Connect(function()
	togglePanel(petsPanel)
end)
passButton.Activated:Connect(function()
	togglePanel(passPanel)
end)

------------------------------------------------------------
-- Pet reveal popup
------------------------------------------------------------
local reveal = Instance.new("Frame")
reveal.Size = UDim2.new(0, 360, 0, 380)
reveal.AnchorPoint = Vector2.new(0.5, 0.5)
reveal.Position = UDim2.new(0.5, 0, 0.5, -20)
reveal.BackgroundColor3 = Color3.fromRGB(30, 30, 60)
reveal.BackgroundTransparency = 0.05
reveal.Visible = false
reveal.ZIndex = 10
reveal.Parent = gui
corner(reveal, 24)
local revealStroke = stroke(reveal, 5, Color3.fromRGB(255, 255, 255))
local viewport = Instance.new("ViewportFrame")
viewport.Size = UDim2.new(1, -40, 0, 230)
viewport.Position = UDim2.new(0, 20, 0, 16)
viewport.BackgroundTransparency = 1
viewport.ZIndex = 11
viewport.Parent = reveal
local vpCam = Instance.new("Camera")
vpCam.FieldOfView = 40
vpCam.Parent = viewport
viewport.CurrentCamera = vpCam
local newTag = label(reveal, { Size = UDim2.new(0, 110, 0, 40), Position = UDim2.new(0, 14, 0, 10), Text = "NEW!", TextColor3 = Color3.fromRGB(255, 240, 80), Rotation = -12, ZIndex = 12 })
local revealName = label(reveal, { Size = UDim2.new(1, -30, 0, 46), Position = UDim2.new(0, 15, 0, 250), Text = "", ZIndex = 11 })
local revealRarity = label(reveal, { Size = UDim2.new(1, -30, 0, 32), Position = UDim2.new(0, 15, 0, 296), Text = "", ZIndex = 11 })
local revealCps = label(reveal, { Size = UDim2.new(1, -30, 0, 30), Position = UDim2.new(0, 15, 0, 332), Text = "", TextColor3 = Color3.fromRGB(140, 255, 140), ZIndex = 11 })
local revealModel = nil
local revealSpin = 0

local function showReveal(info)
	local pet, variant = Config.ParseKey(info.key)
	if not pet then
		return
	end
	if revealModel then
		revealModel:Destroy()
	end
	revealModel = PetBuilder.Build(info.key, 1)
	revealModel.Parent = viewport
	revealSpin = 0
	local rarityColor = Config.Rarities[pet.rarity].color
	revealStroke.Color = rarityColor
	revealName.Text = Config.PetDisplayName(info.key)
	local rarityText = pet.rarity
	if variant.id ~= "Normal" then
		rarityText = variant.name .. " " .. rarityText .. "  (x" .. variant.mult .. ")"
	end
	revealRarity.Text = rarityText
	revealRarity.TextColor3 = rarityColor
	revealCps.Text = "+$" .. Config.Format(Config.PetCps(info.key)) .. " / sec"
	newTag.Visible = info.isNew
	reveal.Visible = true
	pop(reveal)
	catchSound:Play()
	task.delay(3, function()
		reveal.Visible = false
	end)
end

autoScale(cashFrame)
autoScale(bottom)
autoScale(menu)
autoScale(reveal)
autoScale(toastHolder)
workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(rescaleAll)

------------------------------------------------------------
-- Refresh UI from state
------------------------------------------------------------
local function refreshPetsPanel()
	for _, child in ipairs(petsContent:GetChildren()) do
		if child:IsA("Frame") then
			child:Destroy()
		end
	end
	if not state then
		return
	end
	local equippedCount = {}
	for _, key in ipairs(state.equipped) do
		equippedCount[key] = (equippedCount[key] or 0) + 1
	end
	local keys = {}
	for key in pairs(state.pets) do
		if Config.ParseKey(key) then
			table.insert(keys, key)
		end
	end
	table.sort(keys, function(a, b)
		return Config.PetCps(a) > Config.PetCps(b)
	end)
	for i, key in ipairs(keys) do
		local pet = Config.ParseKey(key)
		local tile = Instance.new("Frame")
		tile.LayoutOrder = i
		tile.BackgroundColor3 = Config.Rarities[pet.rarity].color:Lerp(Color3.new(1, 1, 1), 0.5)
		tile.Parent = petsContent
		corner(tile, 14)
		stroke(tile, equippedCount[key] and 4 or 2, equippedCount[key] and Color3.fromRGB(40, 200, 80) or Color3.fromRGB(40, 40, 60))
		local vp = Instance.new("ViewportFrame")
		vp.Size = UDim2.new(1, 0, 0, 80)
		vp.BackgroundTransparency = 1
		vp.Parent = tile
		local cam = Instance.new("Camera")
		cam.FieldOfView = 40
		cam.CFrame = CFrame.lookAt(Vector3.new(-3, 2.5, -9), Vector3.new(0, 1, 0))
		cam.Parent = vp
		vp.CurrentCamera = cam
		PetBuilder.Build(key, 1).Parent = vp
		label(tile, { Size = UDim2.new(1, -8, 0, 22), Position = UDim2.new(0, 4, 0, 80), Text = Config.PetDisplayName(key), TextColor3 = Color3.fromRGB(30, 30, 50), TextStrokeTransparency = 1 })
		label(tile, { Size = UDim2.new(1, -8, 0, 18), Position = UDim2.new(0, 4, 0, 102), Text = "x" .. state.pets[key] .. "  $" .. Config.Format(Config.PetCps(key)) .. "/s", TextColor3 = Color3.fromRGB(30, 120, 50), TextStrokeTransparency = 1 })
		if equippedCount[key] then
			label(tile, { Size = UDim2.new(1, -8, 0, 16), Position = UDim2.new(0, 4, 0, 120), Text = "In pen: " .. equippedCount[key], TextColor3 = Color3.fromRGB(20, 140, 60), TextStrokeTransparency = 1 })
		end
	end
	-- index: pets not found yet
	local found = {}
	for key in pairs(state.pets) do
		local pet = Config.ParseKey(key)
		if pet then
			found[pet.id] = true
		end
	end
	local order = #keys
	for _, pet in ipairs(Config.Pets) do
		if not found[pet.id] then
			order = order + 1
			local tile = Instance.new("Frame")
			tile.LayoutOrder = order
			tile.BackgroundColor3 = Color3.fromRGB(70, 70, 90)
			tile.Parent = petsContent
			corner(tile, 14)
			label(tile, { Size = UDim2.new(1, 0, 0, 70), Position = UDim2.new(0, 0, 0, 10), Text = "?" })
			local zone = Config.Zones[Config.ZoneIndexById[pet.zone]]
			label(tile, { Size = UDim2.new(1, -8, 0, 40), Position = UDim2.new(0, 4, 0, 88), Text = pet.rarity .. "\n" .. zone.name, TextColor3 = Config.Rarities[pet.rarity].color })
		end
	end
end

local playStart = os.clock() -- os.clock() when this visit started (synced from server)

local function refreshGifts()
	if not state then
		return
	end
	local played = os.clock() - playStart
	local claimed = {}
	for _, index in ipairs(state.giftsClaimed or {}) do
		claimed[index] = true
	end
	local ready = 0
	for i, gift in ipairs(Config.Gifts) do
		local claim = giftTiles[i]
		local left = gift.minutes * 60 - played
		if claimed[i] then
			claim.Text = "CLAIMED"
			claim.BackgroundColor3 = Color3.fromRGB(150, 150, 160)
		elseif left <= 0 then
			claim.Text = "CLAIM!"
			claim.BackgroundColor3 = Color3.fromRGB(80, 200, 110)
			ready = ready + 1
		else
			claim.Text = string.format("%d:%02d", math.floor(left / 60), math.floor(left % 60))
			claim.BackgroundColor3 = Color3.fromRGB(120, 120, 140)
		end
	end
	giftButton.Text = ready > 0 and ("GIFTS (" .. ready .. ")") or "GIFTS"
end

local function refresh()
	if not state then
		return
	end
	local rebirths = state.rebirths or 0
	local cost = Config.RebirthCost(rebirths)
	rebirthInfo.Text = "Rebirths: " .. rebirths
		.. "\n\nReset cash, air and upgrades.\nYou KEEP all your pets!"
		.. "\n\nCash bonus: x" .. Config.CashMultiplier(rebirths) .. " -> x" .. Config.CashMultiplier(rebirths + 1)
		.. "\nAir bonus: x" .. Config.AirMultiplier(rebirths) .. " -> x" .. Config.AirMultiplier(rebirths + 1)
	rebirthDo.Text = "REBIRTH ($" .. Config.Format(cost) .. ")"
	rebirthDo.BackgroundColor3 = state.cash >= cost and Color3.fromRGB(170, 90, 255) or Color3.fromRGB(150, 150, 160)
	refreshGifts()
	cashLabel.Text = "$" .. Config.Format(state.cash)
	cpsLabel.Text = "+$" .. Config.Format(state.cps) .. "/s"
	local fill = state.maxAir > 0 and math.clamp(state.air / state.maxAir, 0, 1) or 0
	airFill.Size = UDim2.new(fill, 0, 1, 0)
	local h = Config.HeightFromAir(state.air)
	local zone = Config.ZoneForHeight(h)
	if state.air >= state.maxAir then
		airLabel.Text = "FULL! " .. h .. "m (" .. zone.name .. ") - LAUNCH!"
		airFill.BackgroundColor3 = Color3.fromRGB(255, 160, 60)
	else
		airLabel.Text = "Air " .. Config.Format(state.air) .. " / " .. Config.Format(state.maxAir) .. "   ->  " .. h .. "m"
		airFill.BackgroundColor3 = Color3.fromRGB(100, 200, 255)
	end
	pumpButton.Text = "PUMP! (+" .. Config.Format(state.pumpPower) .. ")"
	if (state.luckyFlights or 0) > 0 then
		launchButton.Text = "LAUNCH\n(3x luck: " .. state.luckyFlights .. ")"
	else
		launchButton.Text = "LAUNCH"
	end
	launchButton.BackgroundColor3 = state.air > 0 and Color3.fromRGB(255, 140, 50) or Color3.fromRGB(150, 150, 160)

	for name, row in pairs(shopRows) do
		local up = Config.Upgrades[name]
		local level = state.upgrades[name] or 1
		local now = up.values[level]
		if level >= #up.values then
			row.info.Text = up.desc .. ": " .. Config.Format(now) .. " (MAX)"
			row.buy.Text = "MAX"
			row.buy.BackgroundColor3 = Color3.fromRGB(150, 150, 160)
		else
			local cost = up.costs[level + 1]
			row.info.Text = up.desc .. ": " .. Config.Format(now) .. " -> " .. Config.Format(up.values[level + 1])
			row.buy.Text = "$" .. Config.Format(cost)
			row.buy.BackgroundColor3 = state.cash >= cost and Color3.fromRGB(80, 200, 110) or Color3.fromRGB(200, 90, 90)
		end
	end
	for passName, buy in pairs(passRows) do
		if state.passes[passName] then
			buy.Text = "OWNED"
			buy.BackgroundColor3 = Color3.fromRGB(120, 120, 140)
		end
	end
end

local lastPetsSignature = ""
Remotes.State.OnClientEvent:Connect(function(newState)
	state = newState
	if state.playSeconds then
		playStart = os.clock() - state.playSeconds
	end
	refresh()
	-- rebuild pet list only when pets changed
	local parts = {}
	for key, count in pairs(state.pets) do
		table.insert(parts, key .. "=" .. count)
	end
	table.sort(parts)
	local sig = table.concat(parts, ",") .. "|" .. table.concat(state.equipped, ",")
	if sig ~= lastPetsSignature then
		lastPetsSignature = sig
		refreshPetsPanel()
	end
	if flight and state.flying then
		flight.sawServerFlying = true
	end
end)

Remotes.Notify.OnClientEvent:Connect(function(text)
	toast(text)
end)

Remotes.PetCaught.OnClientEvent:Connect(function(info)
	showReveal(info)
end)

------------------------------------------------------------
-- Pumping input
------------------------------------------------------------
local lastPump = 0
local holdingPump = false

local function floatText(text)
	local l = label(gui, {
		Size = UDim2.new(0, 160, 0, 40),
		Position = UDim2.new(0.5, math.random(-150, 50), 1, -230),
		Text = text,
		TextColor3 = Color3.fromRGB(170, 230, 255),
	})
	TweenService:Create(l, TweenInfo.new(0.8), { Position = l.Position - UDim2.new(0, 0, 0, 80), TextTransparency = 1, TextStrokeTransparency = 1 }):Play()
	task.delay(0.8, function()
		l:Destroy()
	end)
end

local function pump()
	if flight or not state then
		return
	end
	local now = os.clock()
	if now - lastPump < Config.PumpCooldown + 0.01 then
		return
	end
	lastPump = now
	if state.air >= state.maxAir then
		pop(launchButton)
		return
	end
	Remotes.Pump:FireServer()
	pumpSound:Play()
	pop(pumpButton)
	floatText("+" .. Config.Format(state.pumpPower) .. " air")
end

pumpButton.InputBegan:Connect(function(input)
	if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
		holdingPump = true
		pump()
	end
end)
pumpButton.InputEnded:Connect(function(input)
	if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
		holdingPump = false
	end
end)

-- clicking anywhere in the world also pumps
UserInputService.InputBegan:Connect(function(input, processed)
	if processed then
		return
	end
	if input.UserInputType == Enum.UserInputType.MouseButton1 or input.KeyCode == Enum.KeyCode.E or input.KeyCode == Enum.KeyCode.ButtonR2 then
		pump()
	elseif input.KeyCode == Enum.KeyCode.F or input.KeyCode == Enum.KeyCode.ButtonX then
		Remotes.Launch:FireServer()
	end
end)

launchButton.Activated:Connect(function()
	if flight then
		return
	end
	Remotes.Launch:FireServer()
	pop(launchButton)
end)

------------------------------------------------------------
-- Flight
------------------------------------------------------------
local function getRoot()
	local char = player.Character
	return char and char:FindFirstChild("HumanoidRootPart"), char and char:FindFirstChildOfClass("Humanoid")
end

local function endFlight()
	local root, humanoid = getRoot()
	if root and flight then
		root.AssemblyLinearVelocity = Vector3.zero
		root.CFrame = flight.origin + Vector3.new(0, 3, 0)
	end
	if humanoid then
		humanoid.PlatformStand = false
	end
	flight = nil
	heightLabel.Visible = false
	zoneLabel.Visible = false
end

Remotes.Flight.OnClientEvent:Connect(function(info)
	local _, humanoid = getRoot()
	if humanoid then
		humanoid.PlatformStand = true
	end
	for _, p in ipairs(panels) do
		p.Visible = false
	end
	flight = {
		height = info.height,
		duration = info.duration,
		origin = info.origin,
		t = 0,
		reported = false,
		topTime = nil,
		sawServerFlying = true,
	}
	heightLabel.Visible = true
	zoneLabel.Visible = true
	launchSound:Play()
end)

RunService.Heartbeat:Connect(function(dt)
	if holdingPump then
		pump()
	end
	if not flight then
		return
	end
	local root = getRoot()
	if not root then
		flight = nil
		return
	end
	flight.t = flight.t + dt
	local alpha = math.clamp(flight.t / flight.duration, 0, 1)
	local eased = 1 - (1 - alpha) ^ 2
	local y = flight.height * eased
	local base = flight.origin.Position
	local wobble = math.sin(flight.t * 3) * 1.5
	root.CFrame = CFrame.new(base.X + wobble, base.Y + y, base.Z) * CFrame.Angles(0, flight.t * 0.6, 0)
	root.AssemblyLinearVelocity = Vector3.zero

	local shownHeight = math.floor(y)
	heightLabel.Text = Config.Format(shownHeight) .. " m"
	local zone = Config.ZoneForHeight(shownHeight)
	zoneLabel.Text = zone.name
	zoneLabel.TextColor3 = zone.color

	if alpha >= 1 and not flight.reported then
		flight.reported = true
		flight.topTime = os.clock()
		Remotes.ReachedTop:FireServer()
	end
	-- the server moves us home ~2.5s after the catch; stop when it says we landed
	if flight.topTime then
		local waited = os.clock() - flight.topTime
		if (state and not state.flying and waited > 1) or waited > 9 then
			endFlight()
		end
	end
end)

player.CharacterAdded:Connect(function()
	flight = nil
	heightLabel.Visible = false
	zoneLabel.Visible = false
end)

------------------------------------------------------------
-- Sky colors by height + bobbing pets + reveal spin
------------------------------------------------------------
local atmosphere = Lighting:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere")
atmosphere.Parent = Lighting
local baseAmbient = Lighting.OutdoorAmbient

local petBase = setmetatable({}, { __mode = "k" })
local bobTime = 0

RunService.RenderStepped:Connect(function(dt)
	bobTime = bobTime + dt
	local root = getRoot()
	local y = root and root.Position.Y or 0

	-- day at the ground, night sky in space, pink in the candy galaxy
	local spaceT = math.clamp((y - 600) / 1400, 0, 1)
	Lighting.ClockTime = 14 - spaceT * 14
	atmosphere.Density = 0.3 * (1 - spaceT)
	local galaxyT = math.clamp((y - 6000) / 1500, 0, 1)
	Lighting.OutdoorAmbient = baseAmbient:Lerp(Color3.fromRGB(255, 120, 230), galaxyT * 0.7)

	-- pets bob up and down in pens
	local plotsFolder = workspace:FindFirstChild("Plots")
	if plotsFolder and root then
		for _, plot in ipairs(plotsFolder:GetChildren()) do
			local pen = plot:FindFirstChild("Pen")
			if pen then
				for i, model in ipairs(pen:GetChildren()) do
					if model:IsA("Model") and model.PrimaryPart then
						local base = petBase[model]
						if not base then
							base = model:GetPivot()
							petBase[model] = base
						end
						if (base.Position - root.Position).Magnitude < 200 then
							model:PivotTo(base * CFrame.new(0, math.abs(math.sin(bobTime * 3 + i)) * 0.8, 0))
						end
					end
				end
			end
		end
	end

	-- spin the pet in the reveal popup
	if reveal.Visible and revealModel then
		revealSpin = revealSpin + dt
		local dist = 10
		vpCam.CFrame = CFrame.lookAt(Vector3.new(math.sin(revealSpin) * dist, 3, -math.cos(revealSpin) * dist), Vector3.new(0, 1, 0))
	end
end)

-- gift timers tick even when nothing else changes
task.spawn(function()
	while true do
		task.wait(0.5)
		refreshGifts()
	end
end)

toast("Click or hold PUMP, then LAUNCH from your plot!", Color3.fromRGB(60, 140, 255))
