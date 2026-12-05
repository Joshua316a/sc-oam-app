# Create Star Citizen logo SVG (orange circle on navy background)
star_citizen_svg = '''<svg width="588" height="717" viewBox="0 0 588 717" xmlns="http://www.w3.org/2000/svg">
  <rect width="100%" height="100%" fill="#0a0a0f"/>
  <circle cx="294" cy="358" r="200" fill="#ff6b2c"/>
</svg>'''

# Create Community logo SVG (cyan circle on navy background)
community_svg = '''<svg width="1418" height="1418" viewBox="0 0 1418 1418" xmlns="http://www.w3.org/2000/svg">
  <rect width="100%" height="100%" fill="#0a0a0f"/>
  <circle cx="709" cy="709" r="350" fill="#00d4aa"/>
</svg>'''

with open('/Users/colin/Development/sc-oam-app/web/public/logos/star-citizen-black.svg', 'w') as f:
    f.write(star_citizen_svg)

with open('/Users/colin/Development/sc-oam-app/web/public/logos/community-black.svg', 'w') as f:
    f.write(community_svg)

print("Created logo images:")
print("  web/public/logos/star-citizen-black.svg")
print("  web/public/logos/community-black.svg")