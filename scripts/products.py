"""Short display names. Each selector is defined by the HS codes shown with the results."""
PRODUCTS = {
    'lobster': ('Lobster, live, fresh or chilled', '030632'),
    'frozen': ('Frozen lobster', '030612'),
    'prepared': ('Prepared or preserved lobster', '160530'),
    'softwood': ('Softwood lumber', '440711,440712,440713,440714,440719'),
    'wheat': ('Wheat and meslin', '1001'),
    'oil': ('Crude petroleum oils', '2709'),
    'fish': ('Fish, crustaceans and other aquatic invertebrates', '03'),
    'wood': ('Wood, wood articles and wood charcoal', '44'),
    'all': ('All merchandise', 'All HS chapters'),
}
# Keep existing URL keys above stable. New keys are HS codes prefixed with "hs".
for line in """01 Live animals
02 Meat and edible offal
04 Dairy, eggs, honey and other edible animal products
06 Plants, cut flowers and foliage
07 Vegetables, roots and tubers
08 Fruit, nuts and certain peels
09 Coffee, tea, maté and spices
10 Cereals
11 Milled products, malt, starches, inulin and wheat gluten
12 Oilseeds, other seeds and plants, straw and fodder
15 Fats, oils and waxes
16 Prepared meat, seafood and insects
17 Sugar and sugar confectionery
18 Cocoa and cocoa preparations
19 Cereal, flour, starch and milk preparations, baked goods
20 Prepared fruit, vegetables and nuts
21 Other food preparations
22 Beverages, spirits and vinegar
23 Food industry residues and prepared animal feed
25 Salt, sulphur, stone, plaster, lime and cement
26 Ores, slag and ash
27 Mineral fuels, oils, related products and electricity
28 Inorganic chemicals and related compounds
29 Organic chemicals
30 Pharmaceuticals
31 Fertilizers
33 Essential oils, perfumes and cosmetics
39 Plastics and plastic articles
40 Rubber and rubber articles
47 Pulp, recovered paper and paperboard
48 Paper, paperboard and related articles
49 Books, newspapers and other printed matter
61 Knitted or crocheted apparel and accessories
62 Other apparel and clothing accessories
64 Footwear and related goods
69 Ceramics
70 Glass and glassware
71 Precious stones and metals, jewellery and coins
72 Iron and steel
73 Iron and steel articles
74 Copper and copper articles
75 Nickel and nickel articles
76 Aluminum and aluminum articles
79 Zinc and zinc articles
84 Machinery, reactors, boilers and mechanical appliances
85 Electrical equipment, electronics and parts
86 Railway equipment and traffic signals
87 Road vehicles, tractors and parts
88 Aircraft, spacecraft and parts
89 Ships, boats and floating structures
90 Optical, measuring, medical and related instruments
92 Musical instruments and parts
94 Furniture, bedding, lighting and prefabricated buildings
95 Toys, games and sports equipment
97 Art, collectibles and antiques
0102 Live cattle and other bovines
0201 Beef, fresh or chilled
0202 Frozen beef
0203 Pork, fresh, chilled or frozen
030214 Atlantic and Danube salmon, fresh or chilled, excluding fillets
030312 Frozen Pacific salmon other than sockeye, excluding fillets
030441 Salmon fillets, fresh or chilled
030481 Frozen salmon fillets
030614 Frozen crab
030633 Crab, live, fresh or chilled
030616 Frozen cold-water shrimp and prawns
030617 Other frozen shrimp and prawns
030721 Scallops, live, fresh or chilled
030722 Frozen scallops
0406 Cheese and curd
0409 Natural honey
0701 Potatoes, fresh or chilled
071340 Dried lentils
071310 Dried peas
080810 Fresh apples
080929 Fresh cherries other than sour cherries
081040 Fresh cranberries, blueberries and other Vaccinium fruit
1003 Barley
1004 Oats
1005 Corn (maize)
1201 Soybeans
1205 Canola and other rape or colza seeds
1514 Canola, other rape, colza and mustard oils and fractions
170220 Maple sugar and maple syrup
200410 Frozen prepared potatoes, including fries
2203 Malt beer
2204 Grape wine and certain grape must
220830 Whiskies
2501 Salt, sodium chloride and sea water
2601 Iron ores and concentrates, including roasted iron pyrites
2603 Copper ores and concentrates
261310 Roasted molybdenum ores and concentrates
2701 Coal and solid fuels made from coal
2710 Non-crude petroleum oils, related preparations and waste oils
271111 Liquefied natural gas (LNG)
271121 Natural gas in gaseous form
2716 Electricity
3104 Potash and other potassic fertilizers
4011 New rubber tires
440131 Wood pellets
4403 Rough wood, including logs
4407 Sawn or chipped wood over 6 mm thick
4412 Plywood and similar laminated wood
4703 Chemical wood pulp, soda or sulphate, excluding dissolving grades
4801 Newsprint in rolls or sheets
4901 Printed books, brochures and similar matter
7108 Gold, unwrought, semi-manufactured or powder
7403 Refined copper and copper alloys, unwrought
7601 Unwrought aluminum
8411 Turbojets, turboprops and other gas turbines
8471 Computers, data processing machines and units
8507 Electric storage batteries and related parts
8542 Electronic integrated circuits
8703 Passenger cars and other passenger vehicles, excluding buses
870380 Electric-only passenger cars and similar vehicles
8704 Goods vehicles, including trucks
8708 Motor vehicle parts and accessories
8802 Aircraft and spacecraft, excluding unmanned aircraft of HS 8806
8903 Pleasure and sport boats
9403 Other furniture and parts""".splitlines():
    code, label = line.split(' ', 1)
    PRODUCTS['hs' + code] = (label, code)
