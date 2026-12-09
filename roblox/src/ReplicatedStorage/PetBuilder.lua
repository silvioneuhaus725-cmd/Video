-- Builds cute blocky pets out of parts (no uploaded models needed)

local Config = require(script.Parent.Config)

local PetBuilder = {}

local function part(model, name, size, color, cframe, shape)
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.Color = color
	p.CFrame = cframe
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Massless = true
	p.CastShadow = false
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Material = Enum.Material.SmoothPlastic
	if shape then
		p.Shape = shape
	end
	p.Parent = model
	return p
end

-- key like "SkyKitten:Golden". scale 1 = about 3 studs tall
function PetBuilder.Build(key, scale)
	scale = scale or 1
	local pet, variant = Config.ParseKey(key)
	local model = Instance.new("Model")
	model.Name = key
	if not pet then
		return model
	end

	local color = pet.color
	if variant.id == "Golden" then
		color = Color3.fromRGB(255, 200, 40)
	end
	local s = scale
	local origin = CFrame.new()

	local body = part(model, "Body", Vector3.new(2.4, 2, 2.4) * s, color, origin)
	model.PrimaryPart = body
	local head = part(model, "Head", Vector3.new(1.8, 1.6, 1.6) * s, color, origin * CFrame.new(0, 1.2 * s, -0.9 * s))

	local black = Color3.fromRGB(25, 25, 35)
	local white = Color3.fromRGB(255, 255, 255)
	local pink = Color3.fromRGB(255, 140, 170)
	-- eyes
	for _, x in ipairs({ -0.45, 0.45 }) do
		part(model, "Eye", Vector3.new(0.38, 0.5, 0.1) * s, black, head.CFrame * CFrame.new(x * s, 0.15 * s, -0.81 * s))
		part(model, "Shine", Vector3.new(0.14, 0.14, 0.05) * s, white, head.CFrame * CFrame.new((x + 0.08) * s, 0.28 * s, -0.87 * s))
	end
	-- blush
	for _, x in ipairs({ -0.7, 0.7 }) do
		part(model, "Blush", Vector3.new(0.3, 0.15, 0.05) * s, pink, head.CFrame * CFrame.new(x * s, -0.25 * s, -0.81 * s))
	end
	-- feet
	for _, x in ipairs({ -0.7, 0.7 }) do
		for _, z in ipairs({ -0.7, 0.7 }) do
			part(model, "Foot", Vector3.new(0.6, 0.5, 0.6) * s, color:Lerp(black, 0.15), origin * CFrame.new(x * s, -1.1 * s, z * s))
		end
	end

	local top = head.CFrame * CFrame.new(0, 0.8 * s, 0)
	local ears = pet.ears
	if ears == "long" then
		for _, x in ipairs({ -0.45, 0.45 }) do
			part(model, "Ear", Vector3.new(0.4, 1.4, 0.3) * s, color, top * CFrame.new(x * s, 0.6 * s, 0.1 * s))
			part(model, "EarIn", Vector3.new(0.2, 1.0, 0.05) * s, pink, top * CFrame.new(x * s, 0.6 * s, -0.06 * s))
		end
	elseif ears == "pointy" then
		for _, x in ipairs({ -0.55, 0.55 }) do
			local ear = part(model, "Ear", Vector3.new(0.6, 0.6, 0.3) * s, color, top * CFrame.new(x * s, 0.15 * s, 0) * CFrame.Angles(0, 0, math.rad(45)))
			ear.Name = "Ear"
		end
	elseif ears == "round" then
		for _, x in ipairs({ -0.75, 0.75 }) do
			part(model, "Ear", Vector3.new(0.6, 0.6, 0.6) * s, color:Lerp(black, 0.1), top * CFrame.new(x * s, 0, 0), Enum.PartType.Ball)
		end
	elseif ears == "antenna" then
		for _, x in ipairs({ -0.4, 0.4 }) do
			part(model, "Stick", Vector3.new(0.12, 0.8, 0.12) * s, black, top * CFrame.new(x * s, 0.4 * s, 0))
			part(model, "Tip", Vector3.new(0.35, 0.35, 0.35) * s, pink, top * CFrame.new(x * s, 0.85 * s, 0), Enum.PartType.Ball)
		end
	elseif ears == "crest" then
		for i = 1, 3 do
			part(model, "Crest", Vector3.new(0.25, 0.5 + i * 0.15, 0.25) * s, Color3.fromHSV(i / 6, 0.8, 1), top * CFrame.new(0, 0.2 * s, (i - 2) * 0.3 * s))
		end
	elseif ears == "horns" then
		for _, x in ipairs({ -0.5, 0.5 }) do
			part(model, "Horn", Vector3.new(0.25, 0.8, 0.25) * s, Color3.fromRGB(255, 240, 210), top * CFrame.new(x * s, 0.3 * s, 0.2 * s) * CFrame.Angles(math.rad(-20), 0, math.rad(x > 0 and -15 or 15)))
		end
	elseif ears == "halo" then
		local halo = part(model, "Halo", Vector3.new(0.15, 1.4, 1.4) * s, Color3.fromRGB(255, 240, 120), top * CFrame.new(0, 0.5 * s, 0) * CFrame.Angles(0, 0, math.rad(90)), Enum.PartType.Cylinder)
		halo.Material = Enum.Material.Neon
	elseif ears == "crown" then
		local gold = Color3.fromRGB(255, 205, 40)
		part(model, "CrownBase", Vector3.new(1.4, 0.3, 1.3) * s, gold, top * CFrame.new(0, 0.1 * s, 0))
		for _, x in ipairs({ -0.5, 0, 0.5 }) do
			part(model, "Spike", Vector3.new(0.3, 0.5, 0.3) * s, gold, top * CFrame.new(x * s, 0.45 * s, 0))
		end
		part(model, "Gem", Vector3.new(0.3, 0.3, 0.1) * s, Color3.fromRGB(255, 40, 80), top * CFrame.new(0, 0.1 * s, -0.66 * s))
	end

	-- mini balloon on every pet (it is the game's theme!)
	local balloonColor = Config.Rarities[pet.rarity].color
	part(model, "String", Vector3.new(0.06, 2, 0.06) * s, white, origin * CFrame.new(1 * s, 1.6 * s, 0.9 * s))
	local balloon = part(model, "Balloon", Vector3.new(1.1, 1.3, 1.1) * s, balloonColor, origin * CFrame.new(1 * s, 3 * s, 0.9 * s), Enum.PartType.Ball)
	balloon.Material = Enum.Material.Glass
	balloon.Transparency = 0.1

	if variant.id == "Golden" then
		for _, p in ipairs(model:GetChildren()) do
			if p:IsA("BasePart") and p.Name ~= "Eye" and p.Name ~= "Shine" then
				p.Material = Enum.Material.Foil
			end
		end
	elseif variant.id == "Rainbow" then
		local i = 0
		for _, p in ipairs(model:GetChildren()) do
			if p:IsA("BasePart") and (p.Name == "Body" or p.Name == "Head" or p.Name == "Foot" or p.Name == "Ear") then
				i = i + 1
				p.Color = Color3.fromHSV((i * 0.13) % 1, 0.7, 1)
				p.Material = Enum.Material.Neon
			end
		end
	end

	if pet.rarity == "Legendary" or pet.rarity == "Secret" or variant.id ~= "Normal" then
		local sparkle = Instance.new("Sparkles")
		sparkle.SparkleColor = variant.id == "Normal" and balloonColor or Color3.fromRGB(255, 230, 100)
		sparkle.Parent = body
	end

	return model
end

-- moves a model so its Body sits at cframe
function PetBuilder.PlaceAt(model, cframe)
	if model.PrimaryPart then
		model:PivotTo(cframe)
	end
end

return PetBuilder
