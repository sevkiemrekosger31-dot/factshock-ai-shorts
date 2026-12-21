"""A source-checked first episode, with a lighting experiment timed to the words."""
def yosemite():
    beats = [
        ("Is that falling lava?", "Extreme telephoto looking across the glowing orange ribbon of Horsetail Fall in backlight, delicate illuminated mist drifting to the right against a near-black granite wall. Silver spray around the edges."),
        ("Watch the orange vanish when a cloud moves in.", "Wide documentary landscape, pale silver Horsetail Fall descending from El Capitan in late February, sunset sun hidden by a low cloud, blue haze, silhouettes of pines and a little snow on the rim."),
        ("Same cliff. Same water. What changed?", "Day and sunset light on the waterfall."),
        ("You're looking at Horsetail Fall in Yosemite.", "From the valley floor looking up at imposing El Capitan in Yosemite in late winter, a very thin white Horsetail Fall on the east shoulder. Ponderosa trunks frame the lower corners. Blue afternoon sky."),
        ("In mid to late February, watch where the sun sets.", "Show the low angle of sunset."),
        ("On a clear evening, sunlight hits the water from behind.", "Looking west through tall pine trees up Yosemite Valley, low orange winter sun above a distant ridge, golden light catching the treetops. No waterfall in this view."),
        ("Take away the water, and even a perfect sunset can't do this.", "Sunlight crossing the cliff with and without water."),
        ("But catch them together, and the whole waterfall seems to catch fire.", "Portrait of the sunlit orange Horsetail Fall cascading far down El Capitan in Yosemite, fine translucent cool spray blown across a dark rugged near-vertical granite face, silhouettes of deep-green conifers for scale. Long-lens documentary photograph at twilight."),
        ("Watch it again. Can you spot the spray?", "Compare the bright spray with the darkened falls."),
    ]
    return dict(title="Why This Yosemite Waterfall Looks Like Lava",
                description="Watch the color disappear. One cloud can change the view of Horsetail Fall in Yosemite.",
                hashtags=["#Shorts","#Yosemite","#Firefall"],
                scenes=[dict(narration=a,visual=b) for a,b in beats])
