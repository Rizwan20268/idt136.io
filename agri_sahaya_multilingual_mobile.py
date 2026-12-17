from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, quote_plus
from pathlib import Path
import sqlite3, html, re, time, threading, webbrowser, os

BASE = Path(__file__).resolve().parent
DB = BASE / "agri_sahaya.db"
PORT = int(os.environ.get("PORT", "8000"))

RAW = """Rice|Cereal|20-35°C|100-200 cm, 5 cm standing water|Clay / clay loam, water-holding|5.5-6.5|Kharif (Jun-Nov); Rabi in South & East|110-150 days|20-25 kg/ha (transplant), 60-80 kg/ha (direct)|120:60:40 N:P:K kg/ha, N in 3 splits|Puddle and level field;Raise nursery 25-30 days;Transplant 2-3 seedlings/hill at 20x15 cm;Keep 2-5 cm water;Weed at 20 and 40 days;Drain 10 days before harvest|Blast:diamond spots on leaves, neck rot; tricyclazole, resistant varieties~Bacterial leaf blight:yellow streaks from leaf tips; avoid excess N~Brown spot:oval brown spots; seed treatment, mancozeb
Wheat|Cereal|10-25°C (cool growth, warm ripening)|50-100 cm|Well-drained loam / clay loam|6.0-7.5|Rabi (sow Nov, harvest Mar-Apr)|120-150 days|100-125 kg/ha|120:60:40 N:P:K kg/ha|Deep plough and level;Treat seed;Sow in rows 20 cm apart;Irrigate at crown-root stage (21 days), tillering, flowering, grain filling;Weed at 30-35 days|Yellow rust:yellow stripes on leaves; propiconazole, resistant varieties~Loose smut:black powdery ear heads; carboxin seed treatment~Karnal bunt:black grain interior; use clean seed
Maize|Cereal|21-27°C|50-100 cm|Fertile well-drained loam|5.8-7.0|Kharif, Rabi and Zaid|90-120 days|20-25 kg/ha|120:60:40 N:P:K kg/ha|Prepare ridges;Sow 60x20 cm;Gap fill at 10 days;Earth up at 30 days;Irrigate at tasseling and silking|Turcicum leaf blight:long grey-green lesions; mancozeb~Stalk rot:soft rotting stalks; avoid waterlogging~Fall armyworm:leaf windowing, whorl damage; emamectin spray
Jowar (Sorghum)|Millet|25-32°C|40-100 cm|Black cotton / light loam|6.0-8.0|Kharif and Rabi|100-120 days|10-12 kg/ha|80:40:40 N:P:K kg/ha|Dry ploughing;Sow 45x15 cm;Thin at 15 days;Weed twice;Harvest at hard dough stage|Grain mold:black/pink grains in wet weather; early sowing~Anthracnose:red spots on leaves; mancozeb~Shoot fly:dead heart in seedlings; seed treatment
Bajra (Pearl Millet)|Millet|25-35°C|30-60 cm|Sandy / light loam, drought tolerant|6.5-7.5|Kharif (Jun-Jul sowing)|75-90 days|4-5 kg/ha|80:0:0 N:P:K kg/ha|Light ploughing;Sow 45x10-15 cm;Thin at 2 weeks;One top dressing of N|Downy mildew:pale leaves, green-ear symptom; metalaxyl seed treatment~Ergot:honeydew-like sticky grains; clean seed~Smut:black sori on ears; resistant hybrids
Ragi (Finger Millet)|Millet|20-30°C|50-100 cm|Red loam, light soils|5.0-8.2|Kharif (Jun-Aug)|100-135 days|8-10 kg/ha (nursery 5 kg)|50:40:25 N:P:K kg/ha|Raise nursery;Transplant 25-30 days seedlings at 22x10 cm;One weeding;Harvest ear heads when brown|Blast:neck and finger blast; tricyclazole~Leaf spot:brown spots; mancozeb~Mosaic:mottled leaves; control aphid vectors
Barley|Cereal|12-25°C|40-80 cm|Light loam, tolerates saline|6.5-7.8|Rabi (Nov)|110-130 days|75-100 kg/ha|60:30:20 N:P:K kg/ha|Plough 2-3 times;Sow 22 cm rows;Irrigate at tillering and flowering|Stripe disease:yellow-brown stripes; seed treatment~Covered smut:smutted grains; carboxin~Aphids:curled leaves; neem oil
Chickpea (Chana)|Pulse|20-25°C|40-90 cm|Sandy loam, well-drained|6.0-7.5|Rabi (Oct-Nov)|95-120 days|60-80 kg/ha|20:50:20 N:P:K kg/ha (Rhizobium seed treatment)|Fine seedbed;Treat seed with Rhizobium + Trichoderma;Sow 30x10 cm;Irrigate once at flowering;Nip tips at 30 days|Wilt:sudden drying of plant; resistant varieties, Trichoderma~Ascochyta blight:brown lesions on stems; mancozeb~Pod borer:holes in pods; NPV/spinosad
Pigeon Pea (Tur/Arhar)|Pulse|20-30°C|60-100 cm|Well-drained loam|6.0-7.5|Kharif (Jun-Jul)|150-270 days|15-20 kg/ha|20:50:0 N:P:K kg/ha|Sow 60-75x20 cm;Weed at 30 and 60 days;Pinch tips at 60 days;Intercrop with soybean or millet|Wilt:yellowing and drying; resistant varieties~Sterility mosaic:bushy stunted plants, no pods; control mites~Pod borer:damaged pods; spinosad
Moong (Green Gram)|Pulse|25-35°C|60-75 cm|Loam / sandy loam|6.2-7.2|Kharif and Zaid|60-75 days|15-20 kg/ha|20:40:20 N:P:K kg/ha|Sow 30x10 cm;Rhizobium treatment;One weeding at 20 days;Harvest when 80% pods blacken|Yellow mosaic:yellow patches; control whitefly~Powdery mildew:white powder on leaves; sulphur~Cercospora leaf spot:circular spots; carbendazim
Urad (Black Gram)|Pulse|25-35°C|60-80 cm|Loam / clay loam|6.5-7.8|Kharif and Zaid|70-90 days|15-20 kg/ha|20:40:20 N:P:K kg/ha|Sow 30x10 cm;Treat seed;Weed at 20 days;Irrigate at flowering|Yellow mosaic virus:yellow leaves; whitefly control~Leaf crinkle:crinkled leaves; roguing~Powdery mildew:white coating; sulphur
Lentil (Masoor)|Pulse|18-25°C|35-60 cm|Loam / clay loam|6.0-7.5|Rabi (Oct-Nov)|110-140 days|30-40 kg/ha|20:40:20 N:P:K kg/ha|Fine tilth;Sow 25 cm rows;One irrigation at pre-flowering;Harvest when pods turn brown|Rust:orange pustules; mancozeb~Wilt:drooping plants; seed treatment~Aphids:sticky leaves; imidacloprid/neem
Groundnut|Oilseed|25-30°C|50-100 cm|Sandy loam, well-drained, calcium-rich|6.0-6.5|Kharif and Rabi|100-130 days|100-120 kg/ha kernels|25:50:75 N:P:K kg/ha + gypsum 500 kg/ha|Deep loose seedbed;Sow 30x10 cm;Apply gypsum at flowering;Earth up pegs;Avoid water stress at pegging|Tikka leaf spot:dark spots with yellow halo; chlorothalonil~Collar rot:seedling rot; Trichoderma~Rust:orange pustules; mancozeb
Soybean|Oilseed|20-30°C|60-100 cm|Well-drained loam / black soil|6.0-7.0|Kharif (Jun-Jul)|90-110 days|60-75 kg/ha|25:60:40 N:P:K kg/ha|Broad bed furrow;Seed treatment + Rhizobium;Sow 45x5 cm;Weed at 20-30 days|Yellow mosaic:yellow leaves; control whitefly~Rust:brown pustules; hexaconazole~Girdle beetle:girdled stems; chlorantraniliprole
Mustard (Sarson)|Oilseed|10-25°C|25-40 cm|Light to medium loam|6.0-7.5|Rabi (Oct)|110-140 days|4-5 kg/ha|80:40:40 N:P:K kg/ha + sulphur 40 kg|Fine seedbed;Sow 30x10 cm;Thin at 15-20 days;Irrigate at branching and pod fill|Alternaria blight:concentric spots; mancozeb~White rust:white blisters; metalaxyl~Aphids:colonies on inflorescence; dimethoate/neem
Sunflower|Oilseed|20-27°C|50-75 cm|Loam to clay loam|6.5-8.0|Kharif, Rabi, Zaid|90-110 days|8-10 kg/ha|60:90:60 N:P:K kg/ha|Sow 60x30 cm;Thin to single plant;Hand pollinate if few bees;Harvest when back of head turns yellow-brown|Downy mildew:stunted plants; metalaxyl seed treatment~Alternaria leaf spot:dark spots; mancozeb~Head rot:rotting heads; avoid late rain
Sesame (Til)|Oilseed|25-35°C|50-75 cm|Light sandy loam|5.5-8.0|Kharif and Summer|80-100 days|4-5 kg/ha|50:25:25 N:P:K kg/ha|Sow mixed with sand 30x10 cm;Thin at 15 days;One weeding;Harvest when lower capsules yellow|Phyllody:flowers turn to leafy parts; control leafhopper~Stem rot:wilting; Trichoderma~Leaf curl:curled leaves; whitefly control
Castor|Oilseed|20-30°C|50-75 cm|Well-drained sandy loam|5.0-6.5|Kharif (Jul-Aug)|150-180 days|8-10 kg/ha|60:40:30 N:P:K kg/ha|Sow 90x60 cm;Thin;Harvest spikes in 3-4 pickings|Wilt:yellowing; resistant hybrids~Grey mold:grey fungal growth on spikes; carbendazim~Semilooper:leaf defoliation; neem/quinalphos
Cotton|Fibre|21-30°C|50-100 cm|Deep black / alluvial soil|6.0-8.0|Kharif (Apr-Jun sowing)|150-180 days|1.5-2 kg/ha (hybrid)|100:50:50 N:P:K kg/ha|Deep ploughing;Sow 90x60 cm;Gap fill;Scout bollworm weekly;Pick opened bolls 3-4 times|Bollworm:damaged squares and bolls; IPM, pheromone traps~Leaf curl virus:curled leaves; control whitefly~Bacterial blight:angular water-soaked spots; copper oxychloride
Jute|Fibre|24-37°C|150-250 cm, humid|Alluvial loam, well-drained|6.0-7.5|Kharif (Mar-May sowing)|120-150 days|5-6 kg/ha|60:30:30 N:P:K kg/ha|Fine tilth;Broadcast sow;Thin at 20 days;Cut at 120 days;Ret in clean water 10-15 days|Stem rot:dark stem lesions; carbendazim~Anthracnose:sunken spots; seed treatment~Yellow mite:curled leaves; dicofol/sulphur
Sugarcane|Cash crop|20-35°C|75-150 cm|Deep loam, well-drained|6.5-7.5|Spring (Feb-Mar), Adsali (Jul-Aug)|10-18 months|35,000-40,000 three-bud setts/ha|150:60:60 N:P:K kg/ha|Furrows 90-120 cm;Treat setts;Plant three-bud setts;Irrigate every 7-10 days;Earth up;Trash mulch|Red rot:red internal tissue with white patches; resistant varieties, healthy setts~Smut:black whip from shoot; rogue out~Early shoot borer:dead heart; chlorantraniliprole
Tobacco|Cash crop|20-30°C|50-100 cm|Sandy loam|5.5-7.5|Rabi (nursery Sep-Oct)|120-150 days|3-4 kg/ha (nursery)|100:50:50 N:P:K kg/ha|Nursery 45 days;Transplant;Topping and suckering;Cure leaves|Mosaic:mottled leaves; vector control~Black shank:stem blackening; metalaxyl~Caterpillar:leaf damage; Bt spray
Tea|Plantation|15-30°C|150-300 cm, humid|Acidic well-drained loam, hill slopes|4.5-5.5|Plant Jun-Sep|Perennial; first pick 3-4 years|Clonal cuttings 10,000-13,000/ha|120:60:60 N:P:K kg/ha|Terrace slopes;Plant clones 1.2x0.75 m;Prune cycle 3-5 years;Pluck 2 leaves and a bud|Blister blight:translucent blisters on leaves; copper fungicide~Red spider mite:bronzed leaves; sulphur~Grey blight:grey leaf patches; carbendazim
Coffee|Plantation|15-28°C|150-250 cm|Rich loam, shade grown|6.0-6.5|Plant Jun-Jul|Perennial; first crop 3-4 years|Seedlings 2,500/ha|100:90:100 N:P:K kg/ha|Shade trees;Plant pits 45 cm;Regulate shade;Prune after harvest|Leaf rust:orange powder under leaves; Bordeaux mixture~Berry borer:holes in berries; traps~Black rot:blackened leaves; copper
Rubber|Plantation|25-34°C|200-300 cm|Deep, well-drained laterite|4.5-6.0|Plant Jun-Aug|Perennial; tap after 6-7 years|Budded stumps 450/ha|30:30:30 N:P:K kg/ha|Plant budded stumps;Cover crop;Tap on alternate days early morning|Abnormal leaf fall:premature fall in monsoon; copper spray~Powdery mildew:white powder on leaves; sulphur~Pink disease:pink crust on stems; Bordeaux paste
Coconut|Plantation|25-32°C|100-250 cm|Sandy loam, laterite, coastal|5.2-8.0|Plant Jun-Sep|Perennial; bears in 4-6 years|Seedlings 175/ha|500:320:1200 g N:P2O5:K2O per palm/yr|Pits 1 m cube;Plant 7.5 m apart;Irrigate in summer;Manure twice yearly|Bud rot:rotting of crown; Bordeaux mixture~Root wilt:yellowing leaflets; nutrition management~Rhinoceros beetle:V-cuts in fronds; pheromone traps
Arecanut|Plantation|14-36°C|200-400 cm|Laterite / loam, humid|5.0-7.0|Plant Jun-Jul|Perennial; bears in 6-8 years|Seedlings 1,200/ha|100:40:140 g N:P2O5:K2O per palm|Shade plants initially;Plant 2.7x2.7 m;Irrigate in summer;Spray Bordeaux before monsoon|Koleroga (fruit rot):rotting nuts in rain; Bordeaux 1%~Yellow leaf disease:yellowing fronds; nutrition~Mites:russet leaves; sulphur
Potato|Vegetable|15-20°C|50-75 cm|Sandy loam, loose|5.2-6.4|Rabi (Oct-Nov); hills summer|90-120 days|2,000-2,500 kg/ha tubers|150:60:100 N:P:K kg/ha|Ridges 60 cm;Plant treated tubers 20 cm apart;Earth up at 25-30 days;Dehaulm 10 days before harvest|Late blight:water-soaked brown patches; mancozeb, metalaxyl~Early blight:concentric spots; mancozeb~Black scurf:black crust on tubers; seed treatment
Tomato|Vegetable|18-27°C|60-120 cm|Well-drained loam|6.0-7.0|All year with care|90-140 days|300-400 g/ha seed|120:80:60 N:P:K kg/ha|Raise nursery 25 days;Transplant 60x45 cm;Stake plants;Drip irrigate;Pick red-ripe fruits|Early blight:ringed spots; mancozeb~Leaf curl virus:curled leaves; control whitefly~Bacterial wilt:sudden wilting; resistant rootstock
Onion|Vegetable|13-28°C|65-75 cm|Well-drained loam|6.0-7.0|Kharif, late Kharif, Rabi|100-150 days|8-10 kg/ha nursery|100:50:50 N:P:K kg/ha|Nursery 6-8 weeks;Transplant 15x10 cm;Light frequent irrigation;Stop watering 10 days pre-harvest;Cure bulbs|Purple blotch:purple spots; mancozeb~Basal rot:rotting bulb base; Trichoderma~Thrips:silvery streaks; spinosad
Brinjal (Eggplant)|Vegetable|22-30°C|60-100 cm|Loam, well-drained|5.5-6.6|Kharif, Rabi, Summer|120-180 days|400-500 g/ha|100:50:50 N:P:K kg/ha|Nursery 30-35 days;Transplant 75x60 cm;Stake;Pick tender fruits regularly|Shoot and fruit borer:bored shoots/fruits; remove, pheromone traps~Little leaf:tiny narrow leaves; rogue~Bacterial wilt:wilting; crop rotation
Chilli|Spice|20-30°C|60-150 cm|Well-drained loam|6.0-7.0|Kharif and Rabi|150-180 days|1-1.5 kg/ha|120:60:60 N:P:K kg/ha|Nursery 40-45 days;Transplant 60x45 cm;Avoid waterlogging;Pick red fruits and sun-dry|Anthracnose (fruit rot):sunken spots; carbendazim~Leaf curl:curled leaves; control thrips/mites~Powdery mildew:white powder; sulphur
Okra (Bhindi)|Vegetable|22-35°C|60-100 cm|Sandy loam / loam|6.0-6.8|Kharif and Summer|90-120 days|8-10 kg/ha|100:50:50 N:P:K kg/ha|Sow 45x30 cm;Soak seed overnight;Pick every 2 days|Yellow vein mosaic:yellow veins; control whitefly~Powdery mildew:white powder; sulphur~Fruit borer:bored fruits; neem/spinosad
Cabbage|Vegetable|15-20°C|50-70 cm|Well-drained loam, rich in organic matter|6.0-6.8|Rabi (Sep-Nov)|90-120 days|400-500 g/ha|120:60:60 N:P:K kg/ha|Nursery 4 weeks;Transplant 45x45 cm;Regular irrigation;Harvest firm heads|Black rot:V-shaped yellow lesions; clean seed~Clubroot:swollen roots; lime acid soil~Diamondback moth:leaf holes; Bt spray
Cauliflower|Vegetable|15-20°C|50-70 cm|Rich loam|6.0-7.0|Rabi (Sep-Nov)|90-120 days|400-500 g/ha|120:60:60 N:P:K kg/ha|Nursery 4 weeks;Transplant 45x45 cm;Add boron if hollow stem;Harvest compact curds|Black rot:V-shaped lesions; seed treatment~Downy mildew:yellow patches, white fuzz; metalaxyl~Buttoning:tiny curds; right variety and timing
Garlic|Spice|12-24°C|50-75 cm|Loam, organic-rich|6.0-7.0|Rabi (Oct-Nov)|120-150 days|400-500 kg/ha cloves|100:50:50 N:P:K kg/ha|Break bulbs into cloves;Plant 15x7.5 cm;Mulch;Stop irrigation at maturity;Cure bulbs|Purple blotch:purple spots; mancozeb~White rot:white fungus at base; clean seed~Thrips:silvery leaf streaks; spinosad
Pea (Matar)|Vegetable|10-18°C|40-80 cm|Well-drained loam|6.0-7.5|Rabi (Oct-Nov)|90-120 days|75-100 kg/ha|20:60:40 N:P:K kg/ha|Treat with Rhizobium;Sow 30x5 cm;Stake climbing types;Pick tender pods|Powdery mildew:white coating; sulphur~Wilt:yellowing and wilting; crop rotation~Pod borer:damaged pods; neem/spinosad
Mango|Fruit|24-30°C|75-250 cm, dry spell at flowering|Deep well-drained loam|5.5-7.5|Plant Jul-Aug|Perennial; fruits 4-5 yrs; harvest Apr-Jun|Grafts 100/ha (10x10 m)|1 kg N, 0.5 kg P2O5, 1 kg K2O per mature tree|Pits 1 m cube;Plant grafts;Prune after harvest;Spray at flowering for hoppers;Harvest at maturity|Anthracnose:black spots on flowers and fruit; carbendazim~Powdery mildew:white powder on panicles; sulphur~Mango hopper:sticky honeydew, sooty mold; imidacloprid
Banana|Fruit|20-30°C|100-250 cm|Deep rich loam, well-drained|6.0-7.5|Plant Jun-Jul or Feb-Mar|11-14 months|Tissue culture plants 1,700-2,200/ha|200:60:200 g N:P2O5:K2O per plant|Pits 45 cm;Plant TC plants 1.8x1.8 m;Drip irrigate;Desucker;Prop bunches|Panama wilt:yellowing leaves; healthy suckers, Trichoderma~Sigatoka leaf spot:streaks on leaves; propiconazole~Bunchy top:stunted bunchy leaves; rogue and control aphids
Grapes|Fruit|15-40°C|50-90 cm|Well-drained sandy loam|6.5-7.5|Prune Oct and Apr|Perennial; 120-150 days after pruning|Rooted cuttings 1,100-1,600/ha|Per vine: 270 g N, 180 g P2O5, 270 g K2O|Trellis (bower or Y);Prune twice yearly;Gibberellic acid dip;Drip irrigation;Bunch thinning|Downy mildew:oily patches, white growth; Bordeaux mixture~Powdery mildew:white dust; sulphur~Anthracnose:dark spots on berries; carbendazim
Orange (Citrus)|Fruit|15-30°C|75-250 cm|Well-drained loam|5.5-7.5|Plant Jul-Aug|Perennial; fruits 3-5 years|Budded plants 270-400/ha|600:300:300 g N:P2O5:K2O per tree|Pits 1 m cube;Plant 6x6 m;Prune dead wood;Bahar treatment|Citrus canker:raised lesions with halo; copper oxychloride~Gummosis:gum from trunk; Bordeaux paste~Greening:yellow mottled leaves; control psylla
Apple|Fruit|Cold, chilling 1000-1500 hrs below 7°C|100-125 cm|Deep loam, well-drained hill soil|5.5-6.5|Plant Dec-Feb|Perennial; fruits 4-6 years|Grafts 400-1,000/ha|70 g N, 35 g P, 70 g K per year of age|Dig pits;Plant grafts;Train and prune in winter;Thin fruits;Harvest Aug-Oct|Scab:olive-black spots; captan/mancozeb~Powdery mildew:white powder; sulphur~Woolly aphid:white fluffy masses; chlorpyrifos
Papaya|Fruit|22-26°C|100-150 cm|Well-drained sandy loam|6.0-7.0|Plant Feb-Mar, Jun-Jul|9-12 months to fruit|Seedlings 2,500/ha|200:200:250 g N:P:K per plant/yr|Raise in poly bags;Transplant 1.8x1.8 m;Keep 1 male for 10 females;Avoid waterlogging|Papaya ring spot virus:rings on fruit; rogue, control aphids~Foot rot:rotting stem base; improve drainage~Powdery mildew:white powder; sulphur
Guava|Fruit|23-28°C|100-200 cm|Loam, drought tolerant|4.5-8.2|Plant Jul-Aug|Perennial; fruits 3-4 years|Layers 400-600/ha|600:300:300 g N:P2O5:K2O per tree|Pits 60 cm cube;Plant 6x6 m;Prune after harvest;Bag fruits for fruit fly|Wilt:branch drying; Trichoderma, drainage~Anthracnose:dark fruit spots; carbendazim~Fruit fly:maggots in fruit; traps, bagging
Pomegranate|Fruit|25-35°C|50-75 cm|Light loam / medium black|6.5-7.5|Plant Jul-Aug|Perennial; fruits in 2-3 years|Plants 600/ha|625 g N, 250 g P, 250 g K per tree/yr|Plant 4.5x3 m;Drip irrigate;Bahar treatment;Prune|Bacterial blight (oily spot):oily spots on fruit; streptocycline + copper~Fruit borer:bored fruits; bagging~Wilt:yellowing; drainage
Cashew|Plantation|20-30°C|75-300 cm|Laterite / sandy / red soils|5.0-6.5|Plant Jun-Aug|Perennial; yields 3-4 years|Grafts 200/ha (7x7 m)|500:125:125 g N:P2O5:K2O per tree|Pits 60 cm;Plant grafts;Prune;Harvest fallen nuts Feb-May|Tea mosquito bug:dark lesions on shoots; lambda-cyhalothrin~Anthracnose:dieback; copper~Stem borer:holes with frass; clean and plug
Turmeric|Spice|20-30°C|100-150 cm|Well-drained loam, rich in organic matter|5.0-7.5|Plant Apr-Jun|7-9 months|2,500 kg/ha rhizomes|120:60:60 N:P:K kg/ha|Beds or ridges;Plant seed rhizomes 25x15 cm;Mulch with leaves;Earth up twice;Harvest when leaves dry|Rhizome rot:yellowing and rotting; treat seed, drainage~Leaf blotch:brown spots; mancozeb~Leaf spot:spots; carbendazim
Ginger|Spice|19-28°C|150-300 cm|Well-drained loamy|5.5-6.5|Plant Apr-May|8-9 months|1,500-2,500 kg/ha rhizomes|75:50:50 N:P:K kg/ha|Treat rhizomes;Plant 25x25 cm;Mulch heavily;Earth up;Harvest when leaves yellow|Soft rot:soft smelly rhizomes; treat seed, drainage~Leaf spot:oval spots; mancozeb~Shoot borer:dead heart; malathion
Black Pepper|Spice|23-32°C|200-300 cm, humid|Well-drained laterite / forest loam|5.5-6.5|Plant Jun-Jul|Perennial; yields 3-4 years|Rooted cuttings 1,600-2,000/ha|50:50:150 g N:P2O5:K2O per vine|Plant at base of standards or live supports;Mulch;Train vine up support;Harvest Dec-Feb|Quick wilt (Phytophthora):leaf and vine death; Bordeaux, drainage~Pollu beetle:hollow berries; neem/quinalphos~Slow decline:yellowing; nematode and root management
Cardamom|Spice|10-35°C (shade)|150-400 cm|Forest loam, rich organic|5.0-6.5|Plant Jun-Jul|Perennial; yields 2-3 years|Suckers 2,500/ha|75:75:150 kg N:P2O5:K2O per ha|Shade 50%;Plant suckers 2x2 m;Trash mulch;Harvest every 30-40 days|Katte (mosaic):pale streaks; remove infected clumps, aphid control~Rhizome rot:rotting base; drainage~Thrips:scabby capsules; spinosad
Oats|Cereal|10-25°C|50-90 cm|Loam / clay loam|5.5-7.0|Rabi (Oct-Nov)|100-130 days|80-100 kg/ha|80:40:20 N:P:K kg/ha|Plough and level;Sow in rows 20-25 cm apart;Irrigate at tillering and grain stage|Crown rust:orange spots on leaves; mancozeb~Covered smut:dark grain mass; seed treatment~Aphids:curled leaves; neem spray
Foxtail Millet (Navane)|Millet|20-32°C|35-70 cm|Red loam / sandy loam|5.5-7.5|Kharif (Jun-Jul)|75-90 days|8-10 kg/ha|40:20:0 N:P:K kg/ha|Light tillage;Sow 25-30 cm rows;Thin at 20 days;Weed once|Rust:reddish-brown leaf pustules; mancozeb~Grain smut:darkened grains; clean seed~Shoot fly:wilted central shoot; early sowing
Little Millet (Samai)|Millet|20-32°C|35-70 cm|Light red / gravelly loam|5.2-7.5|Kharif (Jun-Jul)|75-95 days|8-10 kg/ha|40:20:0 N:P:K kg/ha|Prepare fine seedbed;Sow 22-25 cm rows;Weed at 20-25 days|Leaf blight:brown leaf spots; mancozeb~Head smut:blackened panicles; seed treatment~Shoot fly:dead heart; timely sowing
Kodo Millet (Haraka)|Millet|22-32°C|40-70 cm|Sandy / gravelly / red soil|5.0-7.5|Kharif (Jun-Jul)|95-120 days|10-12 kg/ha|40:20:0 N:P:K kg/ha|Plough and level;Sow 22-25 cm rows;Thin and weed at 25 days|Head smut:blackened grains; seed treatment~Leaf spot:small brown leaf spots; mancozeb~Stem borer:bored stems; clean trash
Cowpea (Lobia)|Pulse|25-35°C|50-80 cm|Sandy loam / loam|5.5-7.0|Kharif and Summer|65-85 days|20-25 kg/ha|20:50:20 N:P:K kg/ha|Fine seedbed;Rhizobium seed treatment;Sow 45x15 cm;Light irrigation|Cowpea mosaic:yellow-green leaf mottling; control aphids/whitefly~Powdery mildew:white powder on leaves; sulphur~Pod borer:chewed pods; neem/spinosad
Horse Gram (Huruli)|Pulse|22-32°C|30-60 cm|Red / gravelly / sandy loam|5.5-7.5|Late Kharif / Rabi|90-120 days|20-25 kg/ha|20:40:20 N:P:K kg/ha|Light ploughing;Sow 30x10 cm;Rainfed or one life-saving irrigation|Powdery mildew:white powder on leaves; sulphur~Anthracnose:dark leaf & pod spots; carbendazim~Leaf miner:winding mines in leaves; neem oil
Field Bean (Avare)|Pulse|18-28°C|50-90 cm|Red loam / clay loam|6.0-7.5|Kharif / Rabi|90-150 days|25-30 kg/ha|25:50:25 N:P:K kg/ha|Plough and level;Sow 45x15 cm;Stake or intercrop;Weed twice|Rust:brown spots on leaves; mancozeb~Pod borer:holes in pods; spinosad~Aphids:clusters on tender shoots; neem/dimethoate
Moth Bean|Pulse|25-35°C|25-50 cm|Sandy / arid loam|6.5-8.0|Kharif (Jul)|75-90 days|10-15 kg/ha|10:40:0 N:P:K kg/ha|Light tillage;Sow 30-45 cm rows;Minimal irrigation|Yellow mosaic:yellow patches on leaves; control whitefly~Blight:brown spots on leaves & stems; mancozeb~Jassids:leaf yellowing and curling; neem spray
Safflower (Kusum)|Oilseed|15-30°C|40-70 cm|Deep black / medium loam|6.0-8.0|Rabi (Oct-Nov)|110-140 days|10-15 kg/ha|40:40:0 N:P:K kg/ha|Conserve soil moisture;Sow 45x20 cm;Thin at 20 days|Alternaria leaf spot:brown spots with rings; mancozeb~Wilt:yellowing and wilting plants; resistant varieties~Aphids:infestation on buds; dimethoate/neem
Niger|Oilseed|20-28°C|60-120 cm|Light loam / laterite|5.2-7.0|Kharif (Jul-Aug)|80-100 days|5-8 kg/ha|20:20:0 N:P:K kg/ha|Light tillage;Sow 30x10 cm;Weed once at 20 days|Leaf spot:dark spots on leaves; mancozeb~Cuscuta (dodder):yellow twining threads; uproot early~Caterpillar:leaf feeding; neem spray
Linseed (Alsi)|Oilseed|10-25°C|45-75 cm|Clay loam / alluvial loam|6.0-7.5|Rabi (Oct-Nov)|110-140 days|20-30 kg/ha|50:25:0 N:P:K kg/ha|Fine seedbed;Sow 25-30 cm rows;Irrigate at branching and podding|Rust:bright orange-brown spots; mancozeb~Powdery mildew:white powder on leaves; sulphur~Bud fly:damaged flower buds; neem/dimethoate
Oil Palm|Plantation|24-32°C|200-300 cm|Deep well-drained alluvial / laterite|5.5-7.5|Plant Jun-Sep|Perennial; bears in 3-4 years|Seedlings 143/ha|1200:600:1200 g N:P2O5:K2O per palm/yr|Pits 60 cm cube;Plant 9x9 m triangular;Drip irrigate;Prune dry fronds|Bunch rot:rotting fruit bunches; sanitation & copper~Leaf spot:brown spots on fronds; mancozeb~Rhinoceros beetle:cut fronds; traps & crown cleaning
Jute Mesta|Fibre|25-35°C|100-180 cm|Sandy loam / alluvial soil|6.0-7.5|Kharif (Apr-Jun)|120-150 days|12-15 kg/ha|40:20:20 N:P:K kg/ha|Plough and level;Sow 25-30 cm rows;Thin at 15-20 days;Ret stems|Foot and stem rot:dark rot near base; carbendazim~Leaf spot:brown spots on leaves; mancozeb~Flea beetle:small holes in leaves; neem oil
Hemp|Fibre|15-28°C|70-120 cm|Fertile well-drained loam|6.0-7.5|Kharif (Jun-Jul)|100-130 days|40-60 kg/ha|60:30:30 N:P:K kg/ha|Deep ploughing;Dense sowing for tall stalks;Weed early|Grey mold:grey fuzzy rot on stalks/leaves; improve airflow~Powdery mildew:white leaf coating; sulphur~Aphids:curled leaves; neem spray
Sisal|Fibre|20-32°C|60-120 cm|Dry sandy / rocky / red soil|5.5-8.0|Plant Jun-Aug|Perennial; leaves cut from yr 3|Suckers/bulbils 2,500-4,000/ha|60:30:60 N:P:K kg/ha|Clear scrub;Plant in rows 2.5x1 m;Cut outer mature leaves|Bole rot:rotting base of trunk; good drainage~Leaf spot:dark patches on leaves; copper/mancozeb~Scale insects:crusts on leaves; neem oil
Sweet Potato|Vegetable|20-30°C|75-120 cm|Sandy loam, well-drained|5.5-6.8|Kharif / Rabi|90-120 days|25,000-30,000 vine cuttings/ha|50:50:75 N:P:K kg/ha|Make ridges;Plant vine cuttings;Earth up at 30 days;Harvest tubers|Sweet potato weevil:holes/tunnels in tubers & vines; clean vines & traps~Leaf spot:brown spots on leaves; mancozeb~Scab:corky spots on stems/leaves; healthy cuttings
Carrot|Vegetable|12-22°C|50-75 cm|Deep loose sandy loam|6.0-7.0|Rabi (Oct-Dec)|75-100 days|4-6 kg/ha|60:50:50 N:P:K kg/ha|Fine deep tilth on ridges;Sow 20-30 cm rows;Thin seedlings;Keep soil moist|Alternaria leaf blight:dark spots & yellowing leaves; mancozeb~Powdery mildew:white powder on leaves; sulphur~Root-knot nematode:knotted roots; crop rotation
Radish|Vegetable|12-24°C|40-60 cm|Loose sandy loam|6.0-7.0|Rabi / mild winter|30-60 days|8-10 kg/ha|50:40:50 N:P:K kg/ha|Fine seedbed on ridges;Sow 30x10 cm;Light frequent watering|White rust:white blisters on leaves; metalaxyl~Alternaria leaf spot:small dark spots; mancozeb~Flea beetle:shot-holes in leaves; neem spray
Beetroot|Vegetable|14-24°C|45-70 cm|Rich well-drained loam|6.0-7.5|Rabi (Oct-Nov)|60-90 days|6-8 kg/ha|60:50:60 N:P:K kg/ha|Fine seedbed;Sow 30x10 cm;Thin to single plant;Keep evenly moist|Cercospora leaf spot:grey-brown spots with red border; mancozeb~Downy mildew:yellow leaf patches; good drainage~Leaf miner:winding tracks in leaves; remove affected leaves
Spinach (Palak)|Vegetable|15-25°C|40-70 cm|Fertile loam, rich in humus|6.0-7.5|Rabi and early Spring|45-70 days (multiple cuts)|15-20 kg/ha|80:40:40 N:P:K kg/ha|Level beds;Sow in 20 cm lines;Light watering;Cut leaves every 20-25 days|Cercospora leaf spot:circular spots on leaves; avoid overhead watering~Downy mildew:yellow patches under leaves; spacing~Leaf miner:pale tunnels in leaves; remove damaged leaves
Fenugreek (Methi)|Spice|15-25°C|35-60 cm|Loam / sandy loam|6.0-7.5|Rabi (Oct-Nov)|75-100 days (30-40d greens)|20-25 kg/ha|30:40:20 N:P:K kg/ha|Fine seedbed;Sow 25-30 cm rows;Light irrigation every 10-12 days|Powdery mildew:white powdery coating on leaves; sulphur~Downy mildew:yellow leaf patches; mancozeb~Aphids:sap-sucking on shoots; neem oil
Coriander (Dhania)|Spice|15-25°C|40-75 cm|Well-drained loam / black soil|6.0-7.5|Rabi (Oct-Nov)|40d leaf, 90-110d seed|15-20 kg/ha|40:30:20 N:P:K kg/ha|Crush seeds lightly before sowing;Sow 25-30 cm rows;Light irrigation|Powdery mildew:white powder on leaves/seeds; sulphur~Stem gall:swollen stems and seeds; seed treatment~Aphids:curled shoots; neem spray
Cumin (Jeera)|Spice|15-25°C|25-40 cm|Sandy loam, well-drained|7.0-8.2|Rabi (Nov)|100-120 days|12-15 kg/ha|30:20:0 N:P:K kg/ha|Fine seedbed;Sow 25 cm rows;Light early irrigations;Avoid excess water|Blight:dark spots on leaves and stems; mancozeb~Wilt:yellowing and drying plants; crop rotation~Powdery mildew:white dust on foliage; sulphur
Fennel (Saunf)|Spice|15-25°C|40-70 cm|Rich well-drained loam|6.5-8.0|Rabi (Oct-Nov)|130-160 days|10-12 kg/ha|90:40:0 N:P:K kg/ha|Prepare ridges/beds;Sow 45x20 cm;Irrigate every 12-15 days|Ramularia blight:brown spots on leaves/umbels; mancozeb~Powdery mildew:white powder; sulphur~Aphids:colonies on flower umbels; neem/dimethoate
Ajwain (Carom)|Spice|15-25°C|35-60 cm|Sandy loam / loam|6.5-8.0|Rabi (Oct-Nov)|110-140 days|4-5 kg/ha|40:40:20 N:P:K kg/ha|Fine seedbed;Sow 30-45 cm rows;Light irrigations|Powdery mildew:white powder on leaves; sulphur~Blight:dark leaf spots; mancozeb~Aphids:sap sucking on shoots; neem spray
Bitter Gourd (Karela)|Vegetable|24-32°C|60-100 cm|Sandy loam / loam, organic-rich|6.0-7.0|Kharif and Summer|75-100 days|4-5 kg/ha|100:50:50 N:P:K kg/ha|Sow on pits/ridges;Train vines on trellis;Irrigate every 5-7 days|Downy mildew:yellow angular spots on leaves; mancozeb~Powdery mildew:white powder on leaves; sulphur~Fruit fly:stung rotting fruits; pheromone traps & bagging
Bottle Gourd (Lauki)|Vegetable|24-32°C|60-120 cm|Well-drained sandy loam|6.0-7.5|Kharif and Summer|90-120 days|4-5 kg/ha|100:50:50 N:P:K kg/ha|Sow in pits;Provide bower/trellis;Regular irrigation|Downy mildew:yellow leaf patches; mancozeb~Powdery mildew:white leaf spots; sulphur~Red pumpkin beetle:eats young leaves; neem/carbaryl
Ridge Gourd (Turai)|Vegetable|24-32°C|60-100 cm|Sandy loam / loam|6.0-7.5|Kharif and Summer|80-110 days|4-5 kg/ha|80:40:40 N:P:K kg/ha|Sow on ridges/pits;Train on trellis;Irrigate at flowering|Downy mildew:angular yellow spots on leaves; mancozeb~Anthracnose:dark sunken spots; carbendazim~Fruit fly:damaged fruits; traps & field hygiene
Pumpkin (Kaddu)|Vegetable|22-32°C|60-100 cm|Well-drained loam|6.0-7.5|Kharif and Summer|100-130 days|4-5 kg/ha|100:50:50 N:P:K kg/ha|Sow in pits 2x1.5 m;Apply compost;Irrigate at flowering & fruit set|Powdery mildew:white powdery patches on leaves; sulphur~Downy mildew:yellow leaf spots; mancozeb~Pumpkin beetle:holes in leaves; neem spray
Cucumber (Kheera)|Vegetable|20-30°C|60-100 cm|Sandy loam, well-drained|6.0-7.0|Kharif and Summer|60-80 days|2.5-3.5 kg/ha|80:40:40 N:P:K kg/ha|Sow on raised beds/ridges;Train vines;Light frequent irrigation|Downy mildew:yellow spots on upper leaf; mancozeb~Powdery mildew:white powder; sulphur~Mosaic virus:mottled curled leaves; control aphids
Watermelon|Vegetable|24-35°C|40-60 cm|Sandy loam, well-drained|5.8-7.0|Summer / Zaid (Jan-Mar)|80-100 days|3-4 kg/ha|80:50:50 N:P:K kg/ha|Sow in pits/hills;Avoid standing water;Reduce watering near ripening|Anthracnose:dark spots on leaves & fruit; mancozeb~Fusarium wilt:wilting vines; crop rotation~Fruit fly:fruit punctures; traps & sanitation
Muskmelon|Vegetable|24-34°C|40-60 cm|Sandy loam, well-drained|6.0-7.5|Summer / Zaid (Jan-Mar)|75-95 days|2.5-3.5 kg/ha|80:50:50 N:P:K kg/ha|Sow on raised beds;Keep fruits off wet soil;Moderate irrigation|Powdery mildew:white powder on leaves; sulphur~Downy mildew:yellow leaf spots; mancozeb~Red pumpkin beetle:leaf damage; neem spray
Pineapple|Fruit|22-32°C|100-150 cm|Sandy loam / laterite, well-drained|5.0-6.5|Plant Jun-Sep|15-18 months to crop|Suckers/slips 35,000-45,000/ha|12:4:12 g N:P2O5:K2O per plant|Plant in trenches/beds;Mulch;Harvest when base turns yellow|Heart rot:rotting central leaves; good drainage & copper~Leaf spot:brown spots on leaves; mancozeb~Mealybug:white wax on leaf bases; neem/malathion
Jackfruit|Fruit|24-34°C|150-250 cm|Deep well-drained loam / laterite|5.5-7.5|Plant Jun-Aug|Perennial; bears in 5-7 yrs|Seedlings/grafts 100-150/ha|500:250:250 g N:P2O5:K2O per tree|Pits 1 m cube;Plant 8-10 m apart;Prune dead branches|Pink disease:pinkish coating on branches; Bordeaux paste~Fruit rot:rotting male/female spikes; sanitation~Shoot borer:bored shoots; prune & clean
Sapota (Chikoo)|Fruit|22-32°C|100-200 cm|Deep well-drained loam / alluvial|6.0-8.0|Plant Jun-Sep|Perennial; bears in 3-4 yrs|Grafts 100-120/ha|1000:500:500 g N:P2O5:K2O per tree|Pits 1 m cube;Plant 8-10 m apart;Prune lightly;Harvest mature brown fruits|Leaf spot:brown spots with grey center on leaves; mancozeb~Sooty mold:black film on leaves; control scale/mealybugs~Bud borer:damaged flower buds; neem/quinalphos
Lemon (Lime)|Fruit|20-32°C|75-150 cm|Well-drained sandy loam / loam|5.5-7.5|Plant Jun-Aug|Perennial; bears in 3-4 yrs|Budded/layered plants 275-400/ha|500:250:250 g N:P2O5:K2O per tree|Pits 75 cm cube;Plant 6x6 m;Prune suckers;Irrigate in dry spells|Citrus canker:raised corky spots with yellow halo; copper oxychloride~Leaf miner:silvery zig-zag mines on tender leaves; neem oil~Dieback:twigs drying from tip; prune & copper spray
Custard Apple (Sitaphal)|Fruit|24-34°C|50-90 cm|Light rocky / sandy loam, drought-hardy|6.0-8.0|Plant Jun-Jul|Perennial; bears in 3-4 yrs|Grafts/seedlings 400-500/ha|250:125:125 g N:P2O5:K2O per tree|Pits 60 cm cube;Plant 5x5 m;Light pruning in summer|Anthracnose:black spots on leaves & fruits; carbendazim~Mealybug:white cottony clusters on shoots/fruit; neem/soap spray~Leaf spot:brown leaf spots; mancozeb
Strawberry|Fruit|15-25°C|60-100 cm|Sandy loam rich in organic matter|5.5-6.5|Plant Sep-Nov|120-160 days|Runners 40,000-50,000/ha|100:60:80 N:P:K kg/ha|Raised beds with black mulch;Drip irrigation;Pick ripe red berries|Grey mold (Botrytis):grey fuzzy rot on leaves/berries; airflow & sanitation~Leaf spot:purple-bordered spots on leaves; captan/mancozeb~Powdery mildew:curled leaves with white powder; sulphur
Berseem (Fodder Clover)|Fodder|12-25°C|50-80 cm|Loam / clay loam, good moisture|6.5-7.5|Rabi (Oct-Nov)|150-180 days (5-6 cuts)|20-25 kg/ha|20:60:20 N:P:K kg/ha|Level field for easy irrigation;Sow in standing water or fine bed;Cut every 25-30 days|Root/stem rot:rotting stems in waterlogged patches; improve drainage~Powdery mildew:white powder on leaves; sulphur~Leaf spot:brown spots on foliage; timely cutting
Lucerne (Alfalfa)|Fodder|15-30°C|50-80 cm|Deep well-drained loam|6.5-8.0|Rabi (Oct-Nov)|Perennial (3-4 yrs; 7-9 cuts/yr)|15-20 kg/ha|20:80:40 N:P:K kg/ha|Deep tillage;Rhizobium seed inoculation;Sow 25-30 cm rows;Cut at early bloom|Leaf spot:small dark spots on leaves; timely cutting~Downy mildew:yellowish leaf tops; good drainage~Aphids:curled leaves in spring; neem/timely harvest
Napier Grass (Fodder)|Fodder|20-35°C|100-200 cm|Fertile loam / clay loam|5.5-7.5|Plant Jun-Aug / Feb-Mar|Perennial (cut every 40-45 days)|Stem cuttings/slips 25,000-33,000/ha|150:50:50 N:P:K kg/ha|Furrows 60-75 cm apart;Plant 2-bud setts;Apply N after each cut|Stunt / mosaic:stunted plants with pale leaf stripes; use healthy setts~Leaf spot:brown streaks on leaves; mancozeb~Borer:dead heart in shoots; clean cultivation
Aloe Vera|Medicinal|20-35°C|35-80 cm|Sandy / gravelly well-drained soil|6.5-8.5|Plant Jun-Aug / Feb-Mar|Perennial (harvest leaves yr 1+)|Suckers 15,000-20,000/ha|50:50:50 N:P:K kg/ha|Raised beds;Plant 60x45 cm;Avoid waterlogging;Harvest outer mature leaves|Leaf spot / anthracnose:sunken dark spots on fleshy leaves; drainage & copper~Base/root rot:soft mushy base in wet soil; stop excess watering~Mealybug:white insects on leaf base; neem spray
Ashwagandha|Medicinal|20-35°C|50-75 cm|Sandy loam / light red soil|7.5-8.0|Kharif / late Kharif (Aug-Sep)|150-180 days|10-12 kg/ha|20:20:0 N:P:K kg/ha|Fine tilth;Broadcast or sow 20-30 cm rows;Minimal irrigation|Leaf blight:brown spots on leaves & berries; mancozeb~Wilt / root rot:yellowing & drying plants; avoid waterlogging~Mites/aphids:curled or pale leaves; neem spray
Tulsi (Holy Basil)|Medicinal|20-35°C|60-120 cm|Well-drained loam / sandy loam|6.0-7.5|Plant Jun-Jul / Feb-Mar|Perennial / 90-120d harvest|Nursery seedlings 50,000/ha|60:40:40 N:P:K kg/ha|Raise nursery;Transplant 50x50 cm;Pinch flowers for more leaf yield|Powdery mildew:white powder on leaves; sulphur~Leaf spot:dark spots on leaves; remove affected twigs~Aphids / whitefly:sticky or curled leaves; neem oil spray
Mint (Mentha / Pudina)|Spice|20-30°C|80-120 cm|Fertile well-drained loam|6.0-7.5|Plant Jan-Mar|100-120 days (1-2 cuts)|Suckers/stolons 400-500 kg/ha|120:60:40 N:P:K kg/ha|Ridges/furrows 45-60 cm;Plant suckers;Irrigate every 7-10 days|Rust:orange-brown spots under leaves; mancozeb~Powdery mildew:white coating on leaves; sulphur~Leaf blight:dark patches on leaves; balanced irrigation"""

T = {
    "en": {"home": "Home", "crops": "Crop Guide", "market": "Resource Market", "hero": "Grow smarter. Share better. Farm together.", "sub": "Simple crop guide, crop-matched diseased leaf photos, control steps below each photo, and farmer resource sharing.", "searchcrop": "Search crop name (e.g. Rice, Tomato, Mango)", "explore": "Explore", "conditions": "Growing Conditions", "temp": "Temperature", "rain": "Rain / Water", "soil": "Soil", "ph": "Soil pH", "season": "Season", "duration": "Duration", "seed": "Seed / planting", "fert": "Fertilizer guidance", "steps": "Growing steps", "disease": "Diseased Crop & Leaf Guide", "symptoms": "What to look for", "solution": "How to control", "warning": "Simple field guide only. Always confirm disease and spray dosage with your local agriculture officer or KVK.", "markettitle": "Farmer Resource Exchange", "submarket": "Share or find seeds, tools, machinery and other farm resources.", "add": "Add a resource", "item": "Item name", "qty": "Quantity", "availability": "Availability", "price": "Price (₹)", "location": "Village / district", "contact": "Contact number", "publish": "Publish resource", "search": "Search resources", "resources": "Available resources", "empty": "No matching items found.", "delete": "Delete", "edit": "Edit", "save": "Save changes", "back": "Back", "free": "Free / negotiable", "how": "How AGRI SAHAYA helps farmers", "h1": "Clear crop & soil guide", "h2": "Spot leaf diseases easily", "h3": "Share tools & seeds locally", "countc": "Crops covered", "countr": "Shared resources", "required": "Please fill in item name, quantity and location.", "footer": "Simple, practical farming support for every farmer."},
    "kn": {"home": "ಮುಖಪುಟ", "crops": "ಬೆಳೆ ಮಾರ್ಗದರ್ಶಿ", "market": "ಸಂಪನ್ಮೂಲ ಮಾರುಕಟ್ಟೆ", "hero": "ಚಾಣಾಕ್ಷವಾಗಿ ಬೆಳೆಸಿ. ಉತ್ತಮವಾಗಿ ಹಂಚಿಕೊಳ್ಳಿ. ಒಟ್ಟಾಗಿ ಕೃಷಿ ಮಾಡಿ.", "sub": "ಬೆಳೆ ಮಾಹಿತಿ, ಬೆಳೆಗೆ ತಕ್ಕ ರೋಗಗ್ರಸ್ತ ಎಲೆ ಫೋಟೋಗಳು, ಕೆಳಗೆ ನಿಯಂತ್ರಣ ಕ್ರಮ ಮತ್ತು ರೈತರ ಸಂಪನ್ಮೂಲ ಹಂಚಿಕೆ.", "searchcrop": "ಬೆಳೆ ಹೆಸರು ಹುಡುಕಿ (ಉದಾ: ಭತ್ತ, ಟೊಮ್ಯಾಟೊ)", "explore": "ಹುಡುಕಿ", "conditions": "ಬೆಳೆಯುವ ಪರಿಸ್ಥಿತಿಗಳು", "temp": "ತಾಪಮಾನ", "rain": "ಮಳೆ / ನೀರು", "soil": "ಮಣ್ಣು", "ph": "ಮಣ್ಣಿನ pH", "season": "ಋತು", "duration": "ಅವಧಿ", "seed": "ಬೀಜ / ನೆಡುವಿಕೆ", "fert": "ಗೊಬ್ಬರ ಮಾಹಿತಿ", "steps": "ಬೆಳೆಯುವ ಹಂತಗಳು", "disease": "ರೋಗಗ್ರಸ್ತ ಬೆಳೆ ಮತ್ತು ಎಲೆ ಮಾರ್ಗದರ್ಶಿ", "symptoms": "ಏನು ಗಮನಿಸಬೇಕು", "solution": "ನಿಯಂತ್ರಣ ಕ್ರಮ", "warning": "ಇದು ಸರಳ ಮಾರ್ಗದರ್ಶನ. ಔಷಧ ಬಳಸುವ ಮೊದಲು ಸ್ಥಳೀಯ ಕೃಷಿ ಅಧಿಕಾರಿ / ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರದ ಸಲಹೆ ಪಡೆಯಿರಿ.", "markettitle": "ರೈತರ ಸಂಪನ್ಮೂಲ ವಿನಿಮಯ", "submarket": "ಬೀಜ, ಉಪಕರಣ, ಯಂತ್ರೋಪಕರಣ ಮತ್ತು ಇತರ ಸಂಪನ್ಮೂಲ ಹಂಚಿಕೊಳ್ಳಿ.", "add": "ಸಂಪನ್ಮೂಲ ಸೇರಿಸಿ", "item": "ವಸ್ತುವಿನ ಹೆಸರು", "qty": "ಪ್ರಮಾಣ", "availability": "ಲಭ್ಯತೆ", "price": "ಬೆಲೆ (₹)", "location": "ಗ್ರಾಮ / ಜಿಲ್ಲೆ", "contact": "ದೂರವಾಣಿ ಸಂಖ್ಯೆ", "publish": "ಸಂಪನ್ಮೂಲ ಪ್ರಕಟಿಸಿ", "search": "ಸಂಪನ್ಮೂಲ ಹುಡುಕಿ", "resources": "ಲಭ್ಯವಿರುವ ಸಂಪನ್ಮೂಲಗಳು", "empty": "ಯಾವುದೇ ಮಾಹಿತಿ ಕಂಡುಬಂದಿಲ್ಲ.", "delete": "ಅಳಿಸಿ", "edit": "ತಿದ್ದು", "save": "ಬದಲಾವಣೆ ಉಳಿಸಿ", "back": "ಹಿಂದಕ್ಕೆ", "free": "ಉಚಿತ / ಮಾತುಕತೆ ಮೂಲಕ", "how": "AGRI SAHAYA ರೈತರಿಗೆ ಹೇಗೆ ಸಹಾಯ ಮಾಡುತ್ತದೆ", "h1": "ಬೆಳೆ ಮತ್ತು ಮಣ್ಣಿನ ಮಾಹಿತಿ", "h2": "ಎಲೆ ರೋಗಗಳನ್ನು ಸುಲಭವಾಗಿ ಗುರುತಿಸಿ", "h3": "ಸಂಪನ್ಮೂಲಗಳನ್ನು ಹಂಚಿಕೊಳ್ಳಿ", "countc": "ಮಾರ್ಗದರ್ಶಿ ಬೆಳೆಗಳು", "countr": "ಹಂಚಿದ ಸಂಪನ್ಮೂಲಗಳು", "required": "ವಸ್ತು, ಪ್ರಮಾಣ ಮತ್ತು ಸ್ಥಳ ನಮೂದಿಸಿ.", "footer": "ಪ್ರತಿ ರೈತನಿಗೂ ಸರಳ ಮತ್ತು ಉಪಯುಕ್ತ ಕೃಷಿ ಮಾಹಿತಿ."},
    "hi": {"home": "होम", "crops": "फसल मार्गदर्शिका", "market": "संसाधन बाज़ार", "hero": "समझदारी से उगाएँ। बेहतर साझा करें। मिलकर खेती करें।", "sub": "आसान फसल जानकारी, फसल के अनुसार रोगग्रस्त पत्ती की तस्वीरें, नीचे नियंत्रण उपाय और किसान संसाधन साझा करना।", "searchcrop": "फसल का नाम खोजें (जैसे: धान, टमाटर, आम)", "explore": "खोजें", "conditions": "उगाने की परिस्थितियाँ", "temp": "तापमान", "rain": "वर्षा / पानी", "soil": "मिट्टी", "ph": "मिट्टी का pH", "season": "मौसम", "duration": "अवधि", "seed": "बीज / रोपण", "fert": "उर्वरक जानकारी", "steps": "खेती के चरण", "disease": "रोगग्रस्त फसल और पत्ती मार्गदर्शिका", "symptoms": "क्या लक्षण दिखते हैं", "solution": "कैसे रोकें / नियंत्रण", "warning": "यह सामान्य जानकारी है। दवा का उपयोग करने से पहले स्थानीय कृषि अधिकारी या कृषि विज्ञान केंद्र से सलाह लें।", "markettitle": "किसान संसाधन विनिमय", "submarket": "बीज, औज़ार, मशीन और अन्य कृषि संसाधन साझा करें या खोजें।", "add": "संसाधन जोड़ें", "item": "वस्तु का नाम", "qty": "मात्रा", "availability": "उपलब्धता", "price": "कीमत (₹)", "location": "गाँव / जिला", "contact": "फ़ोन नंबर", "publish": "संसाधन प्रकाशित करें", "search": "संसाधन खोजें", "resources": "उपलब्ध संसाधन", "empty": "कोई जानकारी नहीं मिली।", "delete": "हटाएँ", "edit": "संपादित करें", "save": "बदलाव सहेजें", "back": "वापस", "free": "मुफ़्त / बातचीत योग्य", "how": "AGRI SAHAYA किसानों की कैसे मदद करता है", "h1": "फसल और मिट्टी की जानकारी", "h2": "पत्ती के रोग आसानी से पहचानें", "h3": "औज़ार और बीज साझा करें", "countc": "कुल फसलें", "countr": "साझा संसाधन", "required": "वस्तु, मात्रा और स्थान भरें।", "footer": "हर किसान के लिए सरल और उपयोगी खेती की जानकारी."}
}

def E(x): return html.escape(str(x or ""), quote=True)
def slug(x): return re.sub(r"[^a-z0-9]+", "-", x.lower()).strip("-")

crops = []
for line in RAW.splitlines():
    line = line.strip()
    if not line: continue
    a = line.split("|")
    if len(a) != 12: continue
    ds = []
    for ent in a[11].split("~"):
        n, _, rest = ent.partition(":")
        sy, _, co = rest.partition(";")
        ds.append((n.strip(), sy.strip(), co.strip()))
    crops.append(dict(
        name=a[0].strip(), slug=slug(a[0]), category=a[1].strip(), temp=a[2].strip(),
        rain=a[3].strip(), soil=a[4].strip(), ph=a[5].strip(), season=a[6].strip(),
        duration=a[7].strip(), seed=a[8].strip(), fert=a[9].strip(),
        steps=[s.strip() for s in a[10].split(";") if s.strip()],
        diseases=ds
    ))

by_slug = {c["slug"]: c for c in crops}
categories = sorted({c["category"] for c in crops})

with sqlite3.connect(DB) as c:
    c.execute("""CREATE TABLE IF NOT EXISTS resources(
        id INTEGER PRIMARY KEY, name TEXT, quantity TEXT, availability TEXT,
        price REAL, location TEXT, contact TEXT, created REAL
    )""")

def page(title, body, lang):
    t = T[lang]
    opts = "".join(
        f'<option value="{k}" {"selected" if k == lang else ""}>{v}</option>'
        for k, v in [("en", "English"), ("kn", "ಕನ್ನಡ"), ("hi", "हिन्दी")]
    )
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)} - AGRI SAHAYA</title>
<style>
:root{{
  --g:#12442d;--g2:#1e7a48;--g3:#34a064;--lime:#e2fa9f;--mint:#eaf7ee;
  --bg:#f3f8ee;--card:#ffffff;--ink:#162d20;--muted:#576c5d;--line:#d8e6d4;
  --shadow:0 12px 26px rgba(18,68,45,.07);--shadow-hover:0 20px 40px rgba(18,68,45,.14);
  --radius:22px;
}}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth}}
body{{
  margin:0;
  background:radial-gradient(circle at 90% 4%,#e4f4d8 0%,var(--bg) 45%,#eef5e7 100%);
  color:var(--ink);
  font:16px/1.65 "Segoe UI",system-ui,-apple-system,Arial,'Noto Sans Kannada','Noto Sans Devanagari',sans-serif;
  min-height:100vh;display:flex;flex-direction:column;
}}
header{{
  background:rgba(255,255,255,.92);backdrop-filter:blur(12px);
  position:sticky;top:0;z-index:50;border-bottom:1px solid var(--line);
}}
nav{{
  max-width:1200px;margin:auto;padding:14px 22px;
  display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;
}}
.brand{{
  display:inline-flex;align-items:center;gap:10px;font-size:21px;font-weight:800;
  color:var(--g);text-decoration:none;letter-spacing:-.02em;
}}
.nav-links{{display:flex;align-items:center;gap:8px;flex-wrap:wrap}}
nav a{{
  padding:8px 14px;border-radius:11px;color:var(--g);font-weight:700;
  text-decoration:none;transition:background .16s ease,color .16s ease;
}}
nav a:hover{{background:var(--mint);color:var(--g2)}}
main{{max-width:1200px;width:100%;margin:auto;padding:28px 22px 68px;flex:1}}
.hero{{
  position:relative;overflow:hidden;
  background:linear-gradient(125deg,#0d3825 0%,#1a613c 55%,#2e8d59 100%);
  color:#fff;padding:48px 36px;border-radius:30px;box-shadow:var(--shadow-hover);
}}
.hero::after{{
  content:"";position:absolute;right:-70px;bottom:-80px;width:290px;height:290px;
  border-radius:50%;background:radial-gradient(circle,rgba(226,250,159,.22),transparent 72%);
  pointer-events:none;
}}
.badge{{
  display:inline-block;padding:6px 14px;border-radius:999px;
  background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.22);
  font-size:12px;font-weight:700;letter-spacing:.05em;
}}
h1{{margin:14px 0 10px;font-size:clamp(30px,4.8vw,52px);line-height:1.1;max-width:760px;position:relative;z-index:1}}
.hero p{{max-width:670px;color:#e8f6ec;margin:0 0 22px;font-size:17px;position:relative;z-index:1}}
h2,h3{{color:var(--g);letter-spacing:-.015em}}
h2{{font-size:clamp(22px,2.8vw,29px);margin:0 0 10px}}
.subtext{{color:var(--muted);margin:0 0 16px;font-size:15px}}
.btn,button{{
  display:inline-flex;align-items:center;justify-content:center;gap:8px;
  background:linear-gradient(135deg,var(--g2),var(--g3));color:#fff;border:0;
  border-radius:12px;padding:11px 18px;text-decoration:none;font-weight:700;
  cursor:pointer;box-shadow:0 7px 16px rgba(30,122,72,.22);
  transition:transform .16s ease,box-shadow .16s ease,filter .16s ease;
}}
.btn:hover,button:hover{{transform:translateY(-2px);box-shadow:0 12px 22px rgba(30,122,72,.3);filter:brightness(1.03)}}
.light{{background:var(--lime);color:var(--g)}}
input,select{{
  padding:11px 14px;border:1.5px solid #cde0c9;border-radius:12px;
  font:inherit;max-width:100%;background:#fff;color:var(--ink);
  transition:border-color .16s ease,box-shadow .16s ease;
}}
input:focus,select:focus{{outline:none;border-color:var(--g2);box-shadow:0 0 0 4px rgba(30,122,72,.14)}}
.search{{display:flex;gap:10px;margin:16px 0;flex-wrap:wrap;position:relative;z-index:1}}
.search input{{flex:1;min-width:210px}}
.chips{{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0 18px}}
.chip{{
  padding:7px 14px;border-radius:999px;border:1px solid var(--line);
  background:#fff;color:var(--g);font-size:13px;font-weight:700;cursor:pointer;box-shadow:none;
  transition:all .15s ease;
}}
.chip:hover,.chip.active{{background:var(--g2);color:#fff;border-color:var(--g2)}}
.quick-nav{{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0}}
.quick-nav a{{
  padding:8px 14px;border-radius:11px;background:#fff;border:1px solid var(--line);
  color:var(--g);font-size:13px;font-weight:700;text-decoration:none;
}}
.quick-nav a:hover{{background:var(--mint)}}
.grid,.stats,.facts{{
  display:grid;grid-template-columns:repeat(auto-fill,minmax(245px,1fr));
  gap:18px;margin:16px 0;
}}
.gallery-grid{{
  display:grid;grid-template-columns:repeat(auto-fill,minmax(235px,1fr));
  gap:16px;margin:14px 0 20px;
}}
.card,.panel,.fact,.stat,.disease,.gallery-tile{{
  background:var(--card);border:1px solid var(--line);border-radius:var(--radius);
  padding:18px;box-shadow:var(--shadow);transition:transform .2s ease,box-shadow .2s ease,border-color .2s ease;
}}
.card:hover,.disease:hover,.gallery-tile:hover{{transform:translateY(-3px);box-shadow:var(--shadow-hover);border-color:#b2d2ae}}
.card{{color:inherit;text-decoration:none;display:flex;flex-direction:column;justify-content:space-between}}
.card h3{{margin:4px 0 6px;font-size:19px}}
.card small{{color:var(--muted);font-weight:600}}
.pill{{
  display:inline-block;padding:4px 11px;border-radius:999px;font-size:12px;
  font-weight:700;background:var(--mint);color:var(--g);margin-bottom:6px;width:fit-content;
}}
.stat strong{{display:block;font-size:34px;color:var(--g);line-height:1.1}}
.stat span{{color:var(--muted);font-weight:600}}
.fact small{{display:block;color:var(--muted);font-weight:700;font-size:12px;margin-bottom:4px}}
.fact b{{color:var(--g);font-size:16px}}
.section{{margin-top:34px}}
.warn{{
  padding:14px 16px;background:#fff6e2;border:1px solid #f0d69c;
  border-radius:14px;color:#6b460c;font-weight:600;margin-bottom:14px;
}}
.gallery-box{{
  background:#fff;border:1px solid var(--line);border-radius:24px;
  padding:22px;box-shadow:var(--shadow);margin:14px 0 22px;
}}
.gallery-tile{{padding:14px;border-radius:18px;cursor:pointer;display:flex;flex-direction:column}}
.gallery-tile img{{
  width:100%;height:165px;object-fit:cover;border-radius:13px;
  background:#e9f1e6;display:block;margin-bottom:10px;
}}
.gt-crop{{font-size:12px;font-weight:800;color:var(--g2);text-transform:uppercase}}
.gt-name{{font-size:16px;font-weight:800;color:var(--g);margin:2px 0 6px}}
.gt-look{{font-size:13px;color:var(--ink);margin-bottom:8px}}
.gt-control{{
  background:#eef8f1;border:1px solid #cce7d4;color:var(--g);
  padding:8px 10px;border-radius:10px;font-size:12.5px;font-weight:600;margin-top:auto;
}}
.disease-toolbar{{
  display:flex;align-items:center;gap:10px;flex-wrap:wrap;
  background:#fff;border:1px solid var(--line);padding:12px 14px;
  border-radius:16px;box-shadow:var(--shadow);margin:12px 0 14px;
}}
.disease-toolbar input{{flex:1;min-width:210px;border-radius:10px;padding:10px 12px}}
.clear-btn{{background:#eef4ec;color:var(--g);box-shadow:none;padding:10px 14px}}
.match-count{{font-size:13px;font-weight:700;color:var(--muted)}}
.disease h3{{margin:0 0 8px;font-size:19px}}
.disease-photo{{
  width:100%;height:220px;object-fit:cover;border-radius:14px;
  background:#e9f1e6;display:block;margin:8px 0 6px;cursor:zoom-in;
}}
.photo-status{{font-size:12.5px;color:var(--muted);margin:4px 0 10px}}
.photo-status a{{color:var(--g2);font-weight:800;text-decoration:underline;text-underline-offset:3px}}
.disease-photo[hidden],.gallery-tile img[hidden]{{display:none!important}}
.wiki-disease-link{{display:flex;align-items:center;justify-content:center;gap:8px;margin:12px 0;padding:13px 16px;border-radius:12px;background:linear-gradient(135deg,#e9f5e8,#f3f8ff);border:1px solid #cfe3d0;color:#17633d;font-weight:800;text-decoration:none;transition:all .2s ease}}
.wiki-disease-link:hover{{transform:translateY(-2px);box-shadow:0 8px 20px rgba(24,85,54,.12);background:#e3f2e4}}
.gallery-tile .wiki-disease-link{{font-size:13px;padding:10px;margin-top:10px}}
.disease-photo-card .photo-status{{display:block;line-height:1.55;padding:9px 11px;border-radius:10px;background:#f3f7f1;border:1px solid #e1eadc}}
.gallery-tile .photo-status{{font-size:12px;line-height:1.5;padding:8px;background:#f3f7f1;border-radius:9px}}
.control-below-photo{{
  background:#eaf7ee;border:1px solid #c3e3cd;border-left:4px solid var(--g2);
  padding:11px 13px;border-radius:12px;margin:4px 0 10px;font-size:14.5px;color:var(--ink);
}}
.control-below-photo b{{color:var(--g)}}
.symptom-box{{
  background:#f8fbf6;border:1px solid #e2ece0;
  padding:10px 12px;border-radius:12px;margin:4px 0;font-size:14px;
}}
.precaution-box{{
  background:linear-gradient(135deg,#f3f8ff,#f8fbff);
  border:1px solid #d8e6f5;border-left:4px solid #4b83bd;
  padding:12px 14px;border-radius:13px;margin-top:10px;font-size:13.5px;
}}
.precaution-box b{{color:#285b8d}}
.precaution-box ul{{margin:7px 0 0;padding-left:19px;color:#344b60}}
.precaution-box li{{margin:4px 0}}
.hero{{isolation:isolate}}
.hero::before{{content:"";position:absolute;inset:0;background:linear-gradient(110deg,rgba(255,255,255,.05),transparent 58%);pointer-events:none}}
.section{{scroll-margin-top:90px}}
.card,.panel,.fact,.stat,.disease,.gallery-tile{{backdrop-filter:blur(8px)}}
.disease{{overflow:hidden}}
.disease-photo{{transition:transform .35s ease,filter .35s ease;aspect-ratio:16/10;object-fit:cover;border:1px solid #e0eadc;box-shadow:0 8px 22px rgba(18,68,45,.08)}}
.disease{{position:relative;background:linear-gradient(180deg,#fff 0%,#fbfefb 100%);padding:20px}}
.disease h3{{display:flex;align-items:center;gap:8px;min-height:32px}}
.disease-photo-card .photo-status{{display:flex;align-items:center;gap:6px;min-height:22px}}
.disease-photo-card .photo-status:before{{content:"";display:none}}
.disease-photo-card .photo-status.verified:before{{content:"✓";display:inline-grid;place-items:center;width:19px;height:19px;border-radius:50%;background:#e4f5e8;color:#1d7545;font-weight:900}}
.disease-photo-card .photo-status.missing{{background:#fff8eb;border-color:#f1dfb7;color:#76551e}}
.disease-toolbar{{position:sticky;top:76px;z-index:8;backdrop-filter:blur(12px);background:rgba(255,255,255,.94)}}
.precaution-box{{line-height:1.55}}
.gallery-tile img{{aspect-ratio:16/10;height:auto;box-shadow:0 5px 15px rgba(18,68,45,.08)}}
.btn:focus-visible,button:focus-visible,a:focus-visible{{outline:3px solid #a5d66e;outline-offset:3px}}
@media(prefers-reduced-motion:reduce){{*,*::before,*::after{{scroll-behavior:auto!important;transition:none!important;animation:none!important}}}}
.disease-photo:hover{{transform:scale(1.015);filter:saturate(1.08)}}
.nav-links a{{transition:all .2s ease}}
.translation-status{{font-size:12px;color:#8a5a16;max-width:220px}}
#site-language{{min-width:112px;max-width:100%;padding:9px 30px 9px 11px;border:1px solid var(--line);border-radius:12px;background:#fff;color:var(--g);font-weight:700}}
@media(max-width:760px){{
  nav{{padding:12px 14px;align-items:flex-start}}
  .brand{{font-size:18px}}
  .nav-links{{width:100%;display:flex;gap:7px;overflow:visible;align-items:center}}
  .nav-links a{{font-size:13px;padding:7px 9px;white-space:normal}}
  #site-language{{flex:1;min-width:100px}}
  .translation-status{{flex-basis:100%;max-width:none}}
}}
@media(max-width:650px){{
  main{{padding:18px 14px 48px}}\n  .nav-links{{flex-wrap:wrap}}\n  .nav-links a{{min-height:40px;display:inline-flex;align-items:center}}\n  input,select,textarea,button{{font-size:16px;max-width:100%}}
  .grid,.gallery-grid,.facts{{grid-template-columns:1fr}}
  .disease-photo{{height:205px}}
  .quick-nav a{{flex:1;text-align:center}}
}}
.hidden-card{{display:none!important}}

/* Lightbox Modal */
.modal-backdrop{{
  position:fixed;inset:0;background:rgba(10,24,18,.82);
  display:none;align-items:center;justify-content:center;padding:18px;z-index:200;
}}
.modal-backdrop.open{{display:flex}}
.modal-card{{
  background:#fff;color:var(--ink);max-width:780px;width:100%;
  border-radius:22px;padding:20px;box-shadow:var(--shadow-hover);
}}
.modal-card img{{width:100%;max-height:56vh;object-fit:contain;border-radius:14px;background:#f2f6f0}}
.modal-top{{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:12px}}
.modal-close{{background:#eef4ec;color:var(--g);box-shadow:none;padding:8px 13px}}

#google_translate_element{{position:absolute;left:-9999px;top:-9999px}}
.goog-te-banner-frame,.skiptranslate{{display:none!important}}
body{{top:0!important}}
.formgrid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}}
.field label{{display:block;font-weight:700;margin-bottom:5px;color:var(--g)}}
.field input,.field select{{width:100%}}
.full{{grid-column:1/-1}}
footer{{text-align:center;padding:26px 20px;color:var(--muted);border-top:1px solid var(--line);background:#fff}}
@media(max-width:650px){{
  .hero{{padding:28px 20px;border-radius:22px}}
  .formgrid{{grid-template-columns:1fr}}
  .full{{grid-column:auto}}
}}
</style>
</head>
<body>
<header>
  <nav>
    <a class="brand" href="/"><span>🌾</span><span>AGRI SAHAYA</span></a>
    <div class="nav-links">
      <a href="/">{t['home']}</a>
      <a href="/market">{t['market']}</a>
      <a href="/#crops">{t['crops']}</a>
      <a href="/#diseased-gallery">📚 Crop Disease References</a>
      <select id="site-language" aria-label="Choose language" onchange="translateWholeSite(this.value)">{opts}</select>
    </div>
  </nav>
</header>
<main>{body}</main>
<footer>© {time.localtime().tm_year} AGRI SAHAYA · {t['footer']}</footer>
<div id="google_translate_element"></div>
<script>
/* Whole-page translation: UI labels and crop/disease content are translated together. */
(function () {{
  const supported = {{ en: "English", kn: "ಕನ್ನಡ", hi: "हिन्दी" }};
  let translateReady = false;
  let pendingLanguage = null;

  function setTranslateCookie(code) {{
    const value = "/en/" + code;
    document.cookie = "googtrans=" + value + ";path=/;SameSite=Lax";
    if (location.hostname && location.hostname !== "localhost" &&
        location.hostname !== "127.0.0.1") {{
      document.cookie = "googtrans=" + value + ";path=/;domain=" +
        location.hostname + ";SameSite=Lax";
    }}
  }}

  window.translateWholeSite = function (code) {{
    if (!supported[code]) return;
    localStorage.setItem("agri_sahaya_language", code);
    setTranslateCookie(code);
    if (code === "en") {{
      document.cookie = "googtrans=;expires=Thu, 01 Jan 1970 00:00:00 GMT;path=/";
      location.reload();
      return;
    }}
    pendingLanguage = code;
    const combo = document.querySelector(".goog-te-combo");
    if (combo) {{
      combo.value = code;
      combo.dispatchEvent(new Event("change", {{ bubbles: true }}));
      translateReady = true;
    }} else {{
      const status = document.getElementById("translation-status");
      if (status) status.textContent = "Loading translation…";
      let attempts = 0;
      const wait = setInterval(function () {{
        attempts++;
        const picker = document.querySelector(".goog-te-combo");
        if (picker) {{
          clearInterval(wait);
          picker.value = code;
          picker.dispatchEvent(new Event("change", {{ bubbles: true }}));
          translateReady = true;
          if (status) status.textContent = "";
        }} else if (attempts >= 40) {{
          clearInterval(wait);
          if (status) status.textContent =
            "Translation service is unavailable. Check your internet connection and refresh.";
        }}
      }}, 250);
    }}
  }};

  window.googleTranslateInit = function () {{
    new google.translate.TranslateElement({{
      pageLanguage: "en",
      includedLanguages: "en,kn,hi",
      autoDisplay: false,
      layout: google.translate.TranslateElement.InlineLayout.SIMPLE
    }}, "google_translate_element");
    const saved = localStorage.getItem("agri_sahaya_language") ||
      ((document.cookie.match(/(?:^|;\\s*)googtrans=\\/en\\/(kn|hi)/) || [])[1]) || "en";
    const select = document.getElementById("site-language");
    if (select) select.value = saved;
    if (saved !== "en") {{
      pendingLanguage = saved;
      setTimeout(function () {{ window.translateWholeSite(saved); }}, 500);
    }}
  }};

  const script = document.createElement("script");
  script.src = "https://translate.google.com/translate_a/element.js?cb=googleTranslateInit";
  script.async = true;
  script.onerror = function () {{
    const status = document.getElementById("translation-status");
    if (status) status.textContent =
      "Translation needs an internet connection. Please refresh when online.";
  }};
  document.head.appendChild(script);
}})();
</script>
</body>
</html>"""

def home(lang, term=""):
    t = T[lang]
    shown = [c for c in crops if term.lower() in c["name"].lower()] if term else crops
    cards = "".join(
        f'<a class="card crop-catalog-card" data-category="{E(c["category"])}" data-search="{E((c["name"] + " " + c["category"] + " " + c["season"]).lower())}" href="/crop/{c["slug"]}">'
        f'<div><span class="pill">{E(c["category"])}</span><h3>🌱 {E(c["name"])}</h3><small>{E(c["season"])}</small></div>'
        f'<div style="margin-top:12px;color:var(--g2);font-weight:700;font-size:14px">{t["explore"]} →</div></a>'
        for c in shown
    )
    chips = f'<button type="button" class="chip category-chip active" onclick="setCropCategory(\'all\',this)">All crops</button>' + "".join(
        f'<button type="button" class="chip category-chip" onclick="setCropCategory(\'{E(cat)}\',this)">{E(cat)}</button>'
        for cat in categories
    )
    sample_tiles = "".join(
        f'<div class="gallery-tile" data-crop="{E(c["name"])}" data-disease="{E(c["diseases"][0][0])}" data-symptoms="{E(c["diseases"][0][1])}" data-control="{E(c["diseases"][0][2])}">'
        f'<div class="gt-crop">{E(c["name"])}</div>'
        f'<div class="gt-name">{E(c["diseases"][0][0])}</div>'
        f'<div class="gt-look">Look for: {E(c["diseases"][0][1])}</div>'
        f'<div class="gt-control">Control: {E(c["diseases"][0][2])}</div>'
        f'<a class="wiki-disease-link" href="https://en.wikipedia.org/wiki/Special:Search?search={quote_plus(c["name"] + " " + c["diseases"][0][0] + " plant disease")}" target="_blank" rel="noopener noreferrer">Read disease reference ↗</a></div>'
        for c in crops[:12] if c["diseases"]
    )
    with sqlite3.connect(DB) as con:
        count = con.execute("select count(*) from resources").fetchone()[0]
    body = (
        f'<section class="hero"><span class="badge">🌾 FARMER FIRST · SMART FARMING GUIDE</span>'
        f'<h1>{t["hero"]}</h1><p>{t["sub"]}</p>'
        f'<form class="search" action="/search-crop"><input name="q" list="cropnames" placeholder="{t["searchcrop"]}" oninput="activeCropQuery=this.value;filterCropCatalog()">'
        f'<datalist id="cropnames">{"".join(f"<option>{E(c[chr(110)+chr(97)+chr(109)+chr(101)])}</option>" for c in crops)}</datalist>'
        f'<button>{t["explore"]}</button></form><a class="btn light" href="/market">{t["markettitle"]}</a></section>'
        f'<section class="section" id="crops"><h2>{t["crops"]}</h2><div class="chips">{chips}</div>'
        f'<div class="grid">{cards or t["empty"]}</div>'
        f'<div id="cropEmptyFilter" class="panel" style="display:none">{t["empty"]}</div></section>'
        f'<section class="section gallery-box" id="diseased-gallery"><h2>🍃 Crop-Specific Disease References</h2>'
        f'<p class="subtext">Photos are intentionally removed to avoid incorrect crop images. Open the crop-specific disease reference for further reading.</p>'
        f'<div class="gallery-grid">{sample_tiles}</div></section>'
        f'<section class="section"><h2>{t["how"]}</h2><div class="grid">'
        f'<div class="panel">🌱 {t["h1"]}</div><div class="panel">🍃 {t["h2"]}</div><div class="panel">🤝 {t["h3"]}</div></div></section>'
    )
    return page("Home", body, lang)

def crop_page(c, lang):
    t = T[lang]
    pairs = [(t[k], c[v]) for k, v in [("temp", "temp"), ("rain", "rain"), ("soil", "soil"), ("ph", "ph"), ("season", "season"), ("duration", "duration"), ("seed", "seed"), ("fert", "fert")]]
    facts = "".join(f'<div class="fact"><small>{E(k)}</small><b>{E(v)}</b></div>' for k, v in pairs)
    steps = "".join(f"<li>{E(s)}</li>" for s in c["steps"])
    diseases = "".join(
        f'<article class="disease disease-photo-card" data-crop="{E(c["name"])}" data-disease="{E(n)}" data-symptoms="{E(s)}" data-control="{E(sol)}" data-search-text="{E((n + " " + s + " " + sol).lower())}">'
        f'<h3>🍃 {E(n)}</h3>'
        f'<a class="wiki-disease-link" href="https://en.wikipedia.org/wiki/Special:Search?search={quote_plus(c["name"] + " " + n + " plant disease")}" target="_blank" rel="noopener noreferrer">📖 Read about {E(c["name"])} — {E(n)} on Wikipedia ↗</a>'
        f'<p class="photo-status">No disease photo is displayed here. Open the crop-specific disease reference above.</p>'
        f'<div class="control-below-photo"><b>{t["solution"]}:</b> {E(sol)}</div>'
        f'<div class="symptom-box"><b>{t["symptoms"]}:</b> {E(s)}</div>'
        f'<div class="precaution-box"><b>🛡️ Precautions:</b><ul>'
        f'<li>Use healthy, disease-free seeds or planting material.</li>'
        f'<li>Remove and safely dispose of infected leaves and plant debris.</li>'
        f'<li>Avoid waterlogging; provide proper spacing and airflow.</li>'
        f'<li>Keep tools and the field clean, and monitor the crop regularly.</li>'
        f'<li>Use crop-specific treatments only after confirming the disease with a KVK or agriculture officer.</li>'
        f'</ul></div></article>'
        for n, s, sol in c["diseases"]
    )
    body = (
        f'<a class="btn" href="/">{t["back"]}</a>'
        f'<div style="margin-top:14px"><span class="pill">{E(c["category"])}</span><h2 style="margin:4px 0 0">{E(c["name"])}</h2></div>'
        f'<div class="quick-nav"><a href="#conditions-section">{t["conditions"]}</a><a href="#steps-section">{t["steps"]}</a><a href="#disease-section">{t["disease"]}</a></div>'
        f'<section class="section" id="conditions-section"><h2>{t["conditions"]}</h2><div class="facts">{facts}</div></section>'
        f'<section class="panel section" id="steps-section"><h2>{t["steps"]}</h2><ol style="margin:0;padding-left:20px">{steps}</ol></section>'
        f'<section class="section" id="disease-section"><h2>{t["disease"]}</h2>'
        f'<div class="warn">⚠️ {t["warning"]}</div>'
        f'<div class="disease-toolbar">'
        f'<input id="diseaseSearchInput" type="search" placeholder="Search {E(c["name"])} leaf spots, rust, blight, or control…" oninput="filterDiseases(this.value)">'
        f'<button type="button" class="clear-btn" onclick="document.getElementById(\'diseaseSearchInput\').value=\'\';filterDiseases(\'\')">Clear</button>'
        f'<span class="match-count" id="diseaseMatchCount">{len(c["diseases"])} / {len(c["diseases"])} shown</span>'
        f'</div>'
        f'<div class="chips">'
        f'<button type="button" class="chip d-tag-chip active" onclick="setDiseaseTag(\'all\',this)">All</button>'
        f'<button type="button" class="chip d-tag-chip" onclick="setDiseaseTag(\'spots\',this)">Spots &amp; Blight</button>'
        f'<button type="button" class="chip d-tag-chip" onclick="setDiseaseTag(\'rust\',this)">Rust, Mildew &amp; Rot</button>'
        f'<button type="button" class="chip d-tag-chip" onclick="setDiseaseTag(\'pest\',this)">Pests &amp; Borers</button>'
        f'</div>'
        f'<div class="grid">{diseases}</div></section>'
    )
    return page(c["name"], body, lang)

def market_page(lang, q="", form=False, edit=None):
    t = T[lang]
    with sqlite3.connect(DB) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute("SELECT * FROM resources WHERE name LIKE ? OR location LIKE ? ORDER BY created DESC", (f"%{q}%", f"%{q}%")).fetchall()
        item = con.execute("SELECT * FROM resources WHERE id=?", (edit,)).fetchone() if edit else None
    formhtml = ""
    if form or edit:
        v = dict(item) if item else {}
        action = f"/update/{edit}" if edit else "/add"
        formhtml = (
            f'<section class="panel"><h2>{t["edit"] if edit else t["add"]}</h2>'
            f'<form class="formgrid" method="post" action="{action}">'
            f'<div class="field"><label>{t["item"]} *</label><input name="name" required value="{E(v.get("name", ""))}"></div>'
            f'<div class="field"><label>{t["qty"]} *</label><input name="quantity" required value="{E(v.get("quantity", ""))}"></div>'
            f'<div class="field"><label>{t["availability"]}</label><select name="availability">{"".join(f"<option {"selected" if v.get("availability") == x else ""}>{x}</option>" for x in ["Available", "For rent", "Limited stock"])}</select></div>'
            f'<div class="field"><label>{t["price"]}</label><input type="number" name="price" min="0" step=".01" value="{E(v.get("price", 0))}"></div>'
            f'<div class="field"><label>{t["location"]} *</label><input name="location" required value="{E(v.get("location", ""))}"></div>'
            f'<div class="field"><label>{t["contact"]}</label><input name="contact" value="{E(v.get("contact", ""))}"></div>'
            f'<div class="full"><button>{t["save"] if edit else t["publish"]}</button> <a class="btn" href="/market">{t["back"]}</a></div></form></section>'
        )
    cards = ""
    for r in rows:
        price = f"₹{r['price']:g}" if r["price"] else t["free"]
        rid = r["id"]
        cards += (
            f'<article class="card"><div><span class="pill">{E(r["availability"])}</span><h3>📦 {E(r["name"])}</h3>'
            f'<b style="color:var(--g);font-size:17px">{E(price)}</b>'
            f'<p style="margin:8px 0 14px">{t["qty"]}: {E(r["quantity"])}<br>{t["location"]}: {E(r["location"])}<br>{t["contact"]}: {E(r["contact"])}</p></div>'
            f'<div style="display:flex;gap:8px"><a class="btn" href="/edit/{rid}">{t["edit"]}</a>'
            f'<form method="post" action="/delete/{rid}" onsubmit="return confirm(\'Delete?\')"><button style="background:#b94b3d">{t["delete"]}</button></form></div></article>'
        )
    body = (
        f'<h2>{t["markettitle"]}</h2><p>{t["submarket"]}</p>'
        f'<p><a class="btn" href="/market/new">{t["add"]} +</a></p>{formhtml}'
        f'<form class="search" action="/market"><input name="q" value="{E(q)}" placeholder="{t["search"]}"><button>{t["explore"]}</button></form>'
        f'<section class="section"><h2>{t["resources"]}</h2><div class="grid">{cards or t["empty"]}</div></section>'
    )
    return page(t["market"], body, lang)

class App(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def lang(self):
        cookies = self.headers.get("Cookie", "")
        m = re.search(r"googtrans=/en/(en|kn|hi)", cookies)
        if m: return m.group(1)
        m = re.search(r"agri_lang=(en|kn|hi)", cookies)
        return m.group(1) if m else "en"
    def send(self, s, status=200, headers=None):
        b = s.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        for k, v in (headers or {}).items(): self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)
    def redirect(self, path):
        self.send_response(303)
        self.send_header("Location", path)
        self.end_headers()
    def form(self):
        n = int(self.headers.get("Content-Length", 0))
        return {k: v[0] for k, v in parse_qs(self.rfile.read(n).decode(errors="replace")).items()}
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query); path = u.path; lang = self.lang()
        if path == "/language":
            l = q.get("lang", ["en"])[0]
            if l not in T: l = "en"
            self.send("Language saved. <a href='/'>Continue</a>", headers={"Set-Cookie": f"agri_lang={l}; Path=/; SameSite=Lax"})
            return
        if path == "/": self.send(home(lang)); return
        if path == "/search-crop":
            term = q.get("q", [""])[0].lower()
            found = [c for c in crops if term in c["name"].lower()]
            if len(found) == 1: self.send(crop_page(found[0], lang))
            elif found: self.send(page("Search", "<h2>Choose your crop</h2><div class='grid'>" + "".join(f'<a class="card" href="/crop/{c["slug"]}">{E(c["name"])}</a>' for c in found) + "</div>", lang))
            else: self.send(page("Search", f'<h2>{T[lang]["empty"]}</h2><a href="/">Home</a>', lang))
            return
        if path.startswith("/crop/"):
            c = by_slug.get(path.split("/")[-1])
            self.send(crop_page(c, lang) if c else "Crop not found", 200 if c else 404)
            return
        if path == "/market": self.send(market_page(lang, q.get("q", [""])[0])); return
        if path == "/market/new": self.send(market_page(lang, form=True)); return
        if path.startswith("/edit/"):
            try: self.send(market_page(lang, edit=int(path.split("/")[-1])))
            except: self.send("Invalid listing", 400)
            return
        self.send("Page not found <a href='/'>Home</a>", 404)
    def do_POST(self):
        path = urlparse(self.path).path; d = self.form()
        if path == "/add" or path.startswith("/update/"):
            name = d.get("name", "").strip(); qty = d.get("quantity", "").strip(); loc = d.get("location", "").strip()
            try: price = max(0, float(d.get("price") or 0))
            except: price = 0
            if not name or not qty or not loc:
                self.send(f'<p>{T["en"]["required"]}</p><a href="/market/new">Back</a>')
                return
            vals = (name, qty, d.get("availability", "Available"), price, loc, d.get("contact", ""))
            with sqlite3.connect(DB) as con:
                if path == "/add": con.execute("INSERT INTO resources(name,quantity,availability,price,location,contact,created) VALUES(?,?,?,?,?,?,?)", (*vals, time.time()))
                else:
                    try: rid = int(path.split("/")[-1])
                    except: self.redirect("/market"); return
                    con.execute("UPDATE resources SET name=?,quantity=?,availability=?,price=?,location=?,contact=? WHERE id=?", (*vals, rid))
            self.redirect("/market"); return
        if path.startswith("/delete/"):
            try: rid = int(path.split("/")[-1])
            except: self.redirect("/market"); return
            with sqlite3.connect(DB) as con: con.execute("DELETE FROM resources WHERE id=?", (rid,))
            self.redirect("/market"); return
        self.redirect("/")

def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), App)
    url = f"http://127.0.0.1:{PORT}"
    print("\nAGRI SAHAYA — FARMER SUPPORT")
    print("Open:", url)
    print("Press CTRL+C to stop.\n")
    threading.Timer(1, lambda: webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: print("Server stopped.")
    finally: server.server_close()

if __name__ == "__main__": main()