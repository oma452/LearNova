"""Original evaluation passages (facts written for this repo, no copied text).

Provenance and licence notes live in eval/data/SOURCES.md. Each entry:
(title, passage, [(question, reference_answer), ...]) with 5 questions.
"""

ENGLISH = [
    (
        "Photosynthesis",
        "Photosynthesis is how green plants make glucose from sunlight, water and carbon dioxide. It happens inside chloroplasts, which contain the green pigment chlorophyll. Oxygen is released as a by-product. The rate increases with light intensity until another factor, such as carbon dioxide concentration, becomes limiting.",
        [
            ("Where does photosynthesis happen in a plant cell?", "Inside chloroplasts."),
            ("What green pigment do chloroplasts contain?", "Chlorophyll."),
            ("What gas is released as a by-product of photosynthesis?", "Oxygen."),
            (
                "What three inputs do plants use to make glucose?",
                "Sunlight, water and carbon dioxide.",
            ),
            (
                "What can limit the rate of photosynthesis when light is bright?",
                "Carbon dioxide concentration (a limiting factor).",
            ),
        ],
    ),
    (
        "Cellular respiration",
        "Cellular respiration releases energy from glucose inside mitochondria. Aerobic respiration uses oxygen and produces carbon dioxide and water. Anaerobic respiration in muscles produces lactic acid when oxygen is scarce. The energy released is used for movement, growth and keeping warm.",
        [
            ("Where is energy released from glucose in cells?", "In mitochondria."),
            ("What does aerobic respiration produce besides energy?", "Carbon dioxide and water."),
            ("What builds up in muscles during anaerobic respiration?", "Lactic acid."),
            ("Why do cells respire?", "To release energy for movement, growth and warmth."),
            ("Which type of respiration needs oxygen?", "Aerobic respiration."),
        ],
    ),
    (
        "The water cycle",
        "In the water cycle, water evaporates from seas and lakes, then condenses into clouds. Precipitation falls as rain or snow and collects in rivers and groundwater. Plants release water vapour through transpiration from their leaves. The Sun provides the energy that drives evaporation.",
        [
            (
                "What is evaporation in the water cycle?",
                "Water turning into vapour from seas and lakes.",
            ),
            ("How do clouds form?", "Water vapour condenses."),
            ("What is transpiration?", "Plants releasing water vapour from leaves."),
            ("What drives evaporation in the water cycle?", "Energy from the Sun."),
            ("Where does precipitation collect?", "In rivers and groundwater."),
        ],
    ),
    (
        "Forces and motion",
        "A force is a push or a pull measured in newtons. Friction opposes motion between surfaces in contact. Gravity pulls objects towards the Earth with a field strength of about 10 newtons per kilogram. Balanced forces keep an object at constant speed, while a resultant force causes acceleration.",
        [
            ("What unit measures force?", "Newtons."),
            ("What does friction do to moving objects?", "It opposes their motion."),
            ("What is Earth's gravitational field strength?", "About 10 newtons per kilogram."),
            ("What happens when forces on an object are balanced?", "It stays at constant speed."),
            ("What causes an object to accelerate?", "A resultant (unbalanced) force."),
        ],
    ),
    (
        "Electric circuits",
        "Electric current is the flow of charge measured in amperes with an ammeter in series. Voltage, measured in volts, pushes charge around a circuit. Resistance opposes current and is measured in ohms. In a series circuit the current is the same everywhere, while in parallel branches it splits.",
        [
            (
                "What does an ammeter measure and how is it connected?",
                "Current in amperes, in series.",
            ),
            ("What unit is resistance measured in?", "Ohms."),
            ("What pushes charge around a circuit?", "Voltage."),
            ("How does current behave in a series circuit?", "It is the same everywhere."),
            ("What happens to current in parallel branches?", "It splits between branches."),
        ],
    ),
    (
        "Atoms and elements",
        "Atoms have a nucleus of protons and neutrons surrounded by electrons. The atomic number counts the protons and identifies the element. Isotopes of an element have the same protons but different numbers of neutrons. Electrons occupy shells, and the outer shell decides chemical reactivity.",
        [
            ("What particles are in an atom's nucleus?", "Protons and neutrons."),
            ("What does the atomic number count?", "The number of protons."),
            ("How do isotopes of an element differ?", "They have different numbers of neutrons."),
            ("What decides an element's chemical reactivity?", "Electrons in the outer shell."),
            ("What surrounds the nucleus of an atom?", "Electrons in shells."),
        ],
    ),
    (
        "Acids and alkalis",
        "Acids have a pH below 7 and alkalis have a pH above 7, while neutral solutions are pH 7. Universal indicator changes colour to show pH. Acids react with alkalis in neutralisation to form a salt and water. Strong acids ionise completely in water, but weak acids only partly.",
        [
            ("What pH range do acids have?", "Below 7."),
            ("What is formed when an acid neutralises an alkali?", "A salt and water."),
            ("How does universal indicator show pH?", "It changes colour."),
            ("What is the pH of a neutral solution?", "7."),
            (
                "How do strong and weak acids differ in water?",
                "Strong acids ionise completely, weak acids only partly.",
            ),
        ],
    ),
    (
        "The digestive system",
        "Digestion breaks large food molecules into small soluble ones. Amylase in saliva starts breaking starch into sugars. The stomach uses acid and protease enzymes to digest protein. Most absorption happens in the small intestine, whose villi give a huge surface area.",
        [
            ("What does amylase break down?", "Starch into sugars."),
            ("Where does most absorption happen?", "In the small intestine."),
            ("How do villi help absorption?", "They give a huge surface area."),
            ("What digests protein in the stomach?", "Acid and protease enzymes."),
            (
                "Why must food molecules be broken down?",
                "So they are small and soluble enough to absorb.",
            ),
        ],
    ),
    (
        "Ecosystems",
        "A habitat is where an organism lives, and a population is all the members of one species there. Producers make food by photosynthesis, and consumers eat other organisms. Decomposers such as bacteria break down dead material and recycle nutrients. Removing one species can affect the whole food web.",
        [
            ("What is a population?", "All members of one species in a habitat."),
            ("How do producers get food?", "By photosynthesis."),
            ("What do decomposers do?", "Break down dead material and recycle nutrients."),
            ("What is a habitat?", "Where an organism lives."),
            ("Why can removing one species matter?", "It can affect the whole food web."),
        ],
    ),
    (
        "Waves",
        "Waves transfer energy without transferring matter. The wavelength is the distance between two crests, and frequency counts waves per second in hertz. Sound needs a medium to travel, but light can travel through a vacuum. Amplitude is linked to the loudness of sound and brightness of light.",
        [
            ("What do waves transfer?", "Energy, without transferring matter."),
            ("What unit measures frequency?", "Hertz."),
            ("What can light travel through that sound cannot?", "A vacuum."),
            ("What is wavelength?", "Distance between two crests."),
            ("What does amplitude affect in sound?", "Loudness."),
        ],
    ),
    (
        "Magnetism",
        "Magnets have north and south poles, and like poles repel while opposite poles attract. A magnetic field surrounds a magnet and is strongest at the poles. Electromagnets use a current in a coil and can be switched off. Iron, nickel and cobalt are magnetic materials.",
        [
            ("What happens when like magnetic poles meet?", "They repel."),
            ("Where is a magnetic field strongest?", "At the poles."),
            ("How is an electromagnet made?", "A current flowing in a coil."),
            ("Which magnetic material is named alongside nickel and cobalt?", "Iron."),
            ("What advantage do electromagnets have?", "They can be switched off."),
        ],
    ),
    (
        "The periodic table",
        "The periodic table arranges elements by atomic number into groups and periods. Elements in the same group have similar properties and the same number of outer electrons. Group 1 metals react vigorously with water. Noble gases in group 0 are unreactive because their outer shells are full.",
        [
            (
                "How are elements arranged in the periodic table?",
                "By atomic number, into groups and periods.",
            ),
            ("Why do group elements have similar properties?", "Same number of outer electrons."),
            ("How do group 1 metals react with water?", "Vigorously."),
            ("Why are noble gases unreactive?", "Their outer shells are full."),
            ("Which group contains the noble gases?", "Group 0."),
        ],
    ),
    (
        "Earth and space",
        "The Earth orbits the Sun once a year and rotates on its axis once a day. The tilt of the axis causes the seasons. The Moon orbits the Earth and its phases come from sunlight lighting different parts. Gravity keeps planets in orbit around the Sun.",
        [
            ("How long does Earth take to orbit the Sun?", "One year."),
            ("What causes the seasons?", "The tilt of Earth's axis."),
            (
                "Why does the Moon have phases?",
                "Sunlight lights different parts as it orbits Earth.",
            ),
            ("What keeps planets in orbit?", "Gravity."),
            ("What causes day and night?", "Earth rotating on its axis."),
        ],
    ),
    (
        "Heat transfer",
        "Conduction transfers heat through solids by vibrating particles. Convection currents carry heat in liquids and gases as warm fluid rises. Radiation transfers heat by infrared waves and needs no medium. Dark matt surfaces absorb and emit radiation better than shiny ones.",
        [
            ("How does conduction transfer heat?", "Through vibrating particles in solids."),
            (
                "How do convection currents carry heat?",
                "Warm fluid rises, carrying heat in liquids and gases.",
            ),
            ("Which heat transfer needs no medium?", "Radiation."),
            ("Which surfaces absorb radiation best?", "Dark matt surfaces."),
            ("In which states does convection happen?", "Liquids and gases."),
        ],
    ),
    (
        "Human circulation",
        "The heart pumps blood around the body in a double circulation. Arteries carry blood away from the heart under high pressure with thick walls. Veins return blood at low pressure and contain valves. Capillaries exchange oxygen and glucose with cells through thin walls.",
        [
            ("Which vessels carry blood away from the heart?", "Arteries."),
            (
                "What do veins contain, and at what pressure do they return blood?",
                "Valves; they return blood at low pressure.",
            ),
            ("Where does exchange with cells happen?", "In capillaries."),
            (
                "How are artery walls described, and under what pressure do arteries carry blood?",
                "Thick walls; under high pressure.",
            ),
            (
                "In what type of circulation does the heart pump blood around the body?",
                "A double circulation.",
            ),
        ],
    ),
    (
        "Plant nutrition",
        "Plants need mineral ions from the soil, including nitrates for making proteins. Magnesium is needed to make chlorophyll. Root hair cells absorb water and minerals and have a large surface area. Xylem vessels transport water up the stem, while phloem carries sugars.",
        [
            ("Why do plants need nitrates?", "For making proteins."),
            ("Which mineral is needed for chlorophyll?", "Magnesium."),
            ("What do root hair cells absorb?", "Water and mineral ions."),
            ("Which vessels carry water up the stem?", "Xylem."),
            ("What does phloem transport?", "Sugars."),
        ],
    ),
    (
        "Chemical reactions",
        "In a chemical reaction, atoms are rearranged but never created or destroyed, so mass is conserved. Signs of a reaction include colour change, gas bubbles and temperature change. Exothermic reactions release heat, while endothermic reactions take it in. A catalyst speeds up a reaction without being used up.",
        [
            (
                "Why is mass conserved in reactions?",
                "Atoms are rearranged, not created or destroyed.",
            ),
            ("What does an exothermic reaction do?", "Releases heat."),
            ("What does a catalyst do?", "Speeds up a reaction without being used up."),
            (
                "What sign of a chemical reaction involves bubbles forming?",
                "Gas bubbles.",
            ),
            ("What does an endothermic reaction do?", "Takes in heat."),
        ],
    ),
    (
        "States of matter",
        "In solids particles vibrate in fixed positions, in liquids they slide past each other, and in gases they move freely. Melting and boiling need energy to overcome forces between particles. Diffusion is the spreading of particles from high to low concentration. Gas pressure comes from particles colliding with container walls.",
        [
            ("How do particles move in a gas?", "Freely."),
            ("What is diffusion?", "Particles spreading from high to low concentration."),
            ("What causes gas pressure?", "Particles colliding with container walls."),
            ("Why does boiling need energy?", "To overcome forces between particles."),
            ("How are particles arranged in a solid?", "In fixed positions, vibrating."),
        ],
    ),
    (
        "Genetics",
        "DNA is a double helix that carries genes, which are sections coding for proteins. Chromosomes are long DNA molecules found in the nucleus. Humans have 46 chromosomes in body cells, half from each parent. Alleles are different versions of the same gene, and dominant alleles show even with one copy.",
        [
            ("What shape is DNA?", "A double helix."),
            ("How many chromosomes are in human body cells?", "46."),
            ("What is an allele?", "A different version of the same gene."),
            ("Where are chromosomes found?", "In the nucleus."),
            ("When does a dominant allele show?", "Even with only one copy."),
        ],
    ),
    (
        "Energy resources",
        "Fossil fuels such as coal and gas are non-renewable and release carbon dioxide when burned. Solar, wind and hydroelectric power are renewable but depend on weather. Nuclear power produces no carbon dioxide but creates radioactive waste. Insulation reduces energy wasted from homes.",
        [
            (
                "Name two non-renewable fossil fuels.",
                "Coal and gas.",
            ),
            ("Which renewable resource uses moving water?", "Hydroelectric power."),
            ("What does nuclear power create that is radioactive?", "Radioactive waste."),
            ("How does insulation save energy?", "It reduces heat wasted from homes."),
            ("What gas is released when fossil fuels burn?", "Carbon dioxide."),
        ],
    ),
    (
        "Speed and distance",
        "Speed equals distance divided by time. On a distance-time graph, a steeper gradient means faster speed and a flat line means stationary. Average speed uses total distance over total time. Acceleration is the change in velocity divided by time taken.",
        [
            ("How is speed calculated?", "Distance divided by time."),
            ("What does a flat line on a distance-time graph mean?", "The object is stationary."),
            ("What does a steeper gradient mean?", "Faster speed."),
            ("How is acceleration calculated?", "Change in velocity divided by time."),
            ("How is average speed found?", "Total distance over total time."),
        ],
    ),
    (
        "Separating mixtures",
        "Filtration separates an insoluble solid from a liquid. Evaporation recovers a dissolved solid from solution. Chromatography separates dissolved substances by how far they travel up paper. Distillation separates liquids with different boiling points by condensing vapour.",
        [
            ("How is an insoluble solid separated from liquid?", "By filtration."),
            ("How is a dissolved solid recovered?", "By evaporation."),
            (
                "What does chromatography separate?",
                "Dissolved substances by travel distance on paper.",
            ),
            (
                "How does distillation work?",
                "Liquids boil at different points and vapour condenses.",
            ),
            ("Which method separates sand from water?", "Filtration."),
        ],
    ),
    (
        "The nervous system",
        "Neurones carry electrical impulses around the body. Sensory neurones carry signals from receptors to the spinal cord and brain. Motor neurones carry signals to muscles, which contract. Reflex arcs bypass conscious thought for fast protective responses.",
        [
            ("What carries electrical impulses?", "Neurones."),
            (
                "What do sensory neurones do?",
                "Carry signals from receptors to the spinal cord and brain.",
            ),
            ("What do motor neurones connect to?", "Muscles."),
            ("Why are reflexes fast?", "They bypass conscious thought."),
            ("What happens when a muscle receives a signal?", "It contracts."),
        ],
    ),
    (
        "Pressure",
        "Pressure equals force divided by area, measured in pascals. Sharp knives cut well because a small area gives high pressure. Pressure in liquids increases with depth. Atmospheric pressure is caused by the weight of air above us.",
        [
            ("How is pressure calculated?", "Force divided by area."),
            ("What unit measures pressure?", "Pascals."),
            ("Why do sharp knives cut well?", "Small area gives high pressure."),
            ("How does liquid pressure change with depth?", "It increases."),
            ("What causes atmospheric pressure?", "The weight of air above us."),
        ],
    ),
    (
        "Bonding",
        "Ionic bonding transfers electrons from metals to non-metals, forming charged ions that attract. Covalent bonding shares pairs of electrons between non-metal atoms. Metallic bonding has positive ions in a sea of delocalised electrons, which conduct electricity. Giant ionic lattices have high melting points.",
        [
            (
                "What happens to electrons in ionic bonding?",
                "They transfer from metal to non-metal.",
            ),
            ("What is shared in covalent bonding?", "Pairs of electrons."),
            ("Why do metals conduct electricity?", "Delocalised electrons can move."),
            (
                "What melting points do giant ionic lattices have?",
                "High melting points.",
            ),
            ("What particles form in ionic bonding?", "Charged ions."),
        ],
    ),
    (
        "Disease and immunity",
        "Pathogens such as bacteria and viruses cause infectious disease. White blood cells engulf pathogens and produce antibodies. Vaccines contain dead or weakened pathogens so the body makes memory cells. Antibiotics kill bacteria but do not work on viruses.",
        [
            ("What causes infectious disease?", "Pathogens such as bacteria and viruses."),
            ("What do white blood cells produce?", "Antibodies."),
            (
                "How do vaccines protect us?",
                "The body makes memory cells against weakened pathogens.",
            ),
            (
                "Why do antibiotics not work on viruses?",
                "Antibiotics kill bacteria but do not work on viruses.",
            ),
            ("How do white blood cells destroy pathogens directly?", "They engulf them."),
        ],
    ),
    (
        "Light",
        "Light travels in straight lines and reflects off surfaces with equal angles of incidence and reflection. Refraction bends light when it changes speed between materials. A convex lens converges light to a focal point. White light splits into a spectrum through a prism.",
        [
            (
                "What are the angles in reflection?",
                "Angle of incidence equals angle of reflection.",
            ),
            ("What is refraction?", "Light bending when it changes speed between materials."),
            ("What does a convex lens do to light?", "Converges it to a focal point."),
            ("What splits white light into a spectrum?", "A prism."),
            ("How does light travel?", "In straight lines."),
        ],
    ),
    (
        "Rocks and weathering",
        "Igneous rocks form when magma cools and solidifies. Sedimentary rocks form from compressed layers of sediment and may contain fossils. Metamorphic rocks form when heat and pressure change existing rocks. Weathering breaks rocks down by freeze-thaw, roots and acid rain.",
        [
            ("How do igneous rocks form?", "Magma cools and solidifies."),
            ("Which rocks may contain fossils?", "Sedimentary rocks."),
            ("What forms metamorphic rocks?", "Heat and pressure changing existing rocks."),
            ("Which type of weathering involves plant roots?", "Weathering by roots."),
            ("How do sedimentary rocks form?", "Compressed layers of sediment."),
        ],
    ),
    (
        "Enzymes",
        "Enzymes are biological catalysts made of protein with a specific active site shape. The lock and key model explains why each enzyme fits one substrate. High temperature denatures enzymes by changing the active site shape. pH also affects enzyme activity, with an optimum for each enzyme.",
        [
            ("What are enzymes made of?", "Protein."),
            ("What does the lock and key model explain?", "Each enzyme fits one substrate shape."),
            (
                "What does high temperature do to enzymes?",
                "Denatures them, changing the active site.",
            ),
            (
                "Why does each enzyme fit only one substrate?",
                "Its active site has a specific shape.",
            ),
            ("How does pH affect enzymes?", "Each enzyme has an optimum pH."),
        ],
    ),
    (
        "Electricity generation",
        "Power stations burn fuel to heat water into steam that spins turbines. The turbine turns a generator, where a magnet rotating in coils induces voltage. The national grid transmits electricity at high voltage to reduce energy loss in cables. Transformers step voltage up for transmission and down for homes.",
        [
            ("What spins the turbine in a power station?", "Steam from heated water."),
            (
                "How does a generator produce voltage?",
                "A magnet rotating in coils induces voltage.",
            ),
            ("Why is electricity transmitted at high voltage?", "To reduce energy loss in cables."),
            ("What do transformers do?", "Step voltage up or down."),
            (
                "What does the national grid do?",
                "It transmits electricity at high voltage to reduce energy loss in cables.",
            ),
        ],
    ),
]

ARABIC = [
    (
        "التمثيل الضوئي",
        "التمثيل الضوئي هو عملية تصنع بها النباتات الخضراء الجلوكوز من ضوء الشمس والماء وثاني أكسيد الكربون. تحدث العملية داخل البلاستيدات الخضراء التي تحتوي على صبغة الكلوروفيل. وينطلق الأكسجين كناتج جانبي. وتزداد سرعة العملية بزيادة شدة الضوء حتى يصبح عامل آخر محدودا.",
        [
            ("أين تحدث عملية التمثيل الضوئي؟", "داخل البلاستيدات الخضراء."),
            ("ما الصبغة الخضراء في أوراق النبات؟", "الكلوروفيل."),
            ("ما الغاز المنطلق من التمثيل الضوئي؟", "الأكسجين."),
            (
                "ما الذي يستخدمه النبات لصنع الجلوكوز؟",
                "ضوء الشمس والماء وثاني أكسيد الكربون.",
            ),
            (
                "ماذا يحدث لسرعة التمثيل الضوئي عند زيادة شدة الضوء؟",
                "تزداد حتى يصبح عامل آخر محدودا.",
            ),
        ],
    ),
    (
        "التنفس الخلوي",
        "يحرر التنفس الخلوي الطاقة من الجلوكوز داخل الميتوكوندريا. ويستخدم التنفس الهوائي الأكسجين وينتج ثاني أكسيد الكربون والماء. أما التنفس اللاهوائي في العضلات فينتج حمض اللاكتيك عند نقص الأكسجين. وتستخدم الطاقة في الحركة والنمو والحفاظ على حرارة الجسم.",
        [
            ("أين تحرر الطاقة من الجلوكوز؟", "داخل الميتوكوندريا."),
            ("ما نواتج التنفس الهوائي؟", "ثاني أكسيد الكربون والماء والطاقة."),
            ("ما الذي يتراكم في العضلات عند نقص الأكسجين؟", "حمض اللاكتيك."),
            ("لماذا تتنفس الخلايا؟", "لتحرير الطاقة للحركة والنمو."),
            ("أي نوع من التنفس يحتاج إلى الأكسجين؟", "التنفس الهوائي."),
        ],
    ),
    (
        "دورة الماء",
        "في دورة الماء يتبخر الماء من البحار والبحيرات ثم يتكاثف مكونا السحب. ويسقط المطر أو الثلج ويتجمع في الأنهار والمياه الجوفية. وتطلق النباتات بخار الماء من أوراقها في عملية النتح. وتوفر الشمس الطاقة اللازمة للتبخر.",
        [
            ("كيف تتكون السحب؟", "بتكاثف بخار الماء."),
            ("ما عملية النتح؟", "إطلاق النباتات بخار الماء من الأوراق."),
            ("ما مصدر طاقة التبخر؟", "الشمس."),
            ("أين يتجمع ماء المطر؟", "في الأنهار والمياه الجوفية."),
            ("من أين يتبخر الماء؟", "من البحار والبحيرات."),
        ],
    ),
    (
        "القوى والحركة",
        "القوة دفع أو شد وتقاس بالنيوتن. ويقاوم الاحتكاك حركة الأجسام المتلامسة. وتجذب الجاذبية الأجسام نحو الأرض بقوة تقارب عشرة نيوتن لكل كيلوجرام. وإذا توازنت القوى بقي الجسم بسرعة ثابتة، أما القوة المحصلة فتسبب التسارع.",
        [
            ("بم تقاس القوة؟", "بالنيوتن."),
            ("ماذا يفعل الاحتكاك بالأجسام المتحركة؟", "يقاوم حركتها."),
            ("كم تبلغ شدة مجال جاذبية الأرض تقريبا؟", "عشرة نيوتن لكل كيلوجرام."),
            ("ماذا يحدث عند توازن القوى؟", "يبقى الجسم بسرعة ثابتة."),
            ("ما الذي يسبب التسارع؟", "القوة المحصلة."),
        ],
    ),
    (
        "الدوائر الكهربائية",
        "التيار الكهربائي هو تدفق الشحنات ويقاس بالأمبير بواسطة الأميتر الموصول على التوالي. ويدفع الجهد الشحنات في الدائرة ويقاس بالفولت. وتقاوم المقاومة التيار وتقاس بالأوم. وفي دائرة التوالي يكون التيار واحدا في كل مكان، أما في التوازي فيتفرع بين الفروع.",
        [
            ("بم يقاس التيار الكهربائي؟", "بالأمبير."),
            ("كيف يوصل الأميتر؟", "على التوالي."),
            ("بم تقاس المقاومة؟", "بالأوم."),
            ("كيف يكون التيار في دائرة التوالي؟", "واحدا في كل مكان."),
            ("ماذا يحدث للتيار في التوازي؟", "يتفرع بين الفروع."),
        ],
    ),
    (
        "الذرات والعناصر",
        "تتكون الذرة من نواة فيها بروتونات ونيوترونات تحيط بها إلكترونات. ويدل العدد الذري على عدد البروتونات ويميز العنصر. وتتشابه نظائر العنصر في البروتونات وتختلف في النيوترونات. وتحدد إلكترونات الغلاف الخارجي نشاط العنصر الكيميائي.",
        [
            ("ما جسيمات نواة الذرة؟", "البروتونات والنيوترونات."),
            ("على ماذا يدل العدد الذري؟", "عدد البروتونات."),
            ("كيف تختلف نظائر العنصر؟", "في عدد النيوترونات."),
            ("ما الذي يحدد نشاط العنصر؟", "إلكترونات الغلاف الخارجي."),
            ("ما الذي يحيط بنواة الذرة؟", "الإلكترونات."),
        ],
    ),
    (
        "الأحماض والقلويات",
        "درجة حموضة الأحماض أقل من سبعة والقلويات أكبر من سبعة والمحاليل المتعادلة سبعة. ويغير الكاشف العام لونه ليدل على درجة الحموضة. ويتفاعل الحمض مع القلوي في التعادل مكونا ملحا وماء. وتتأين الأحماض القوية تماما في الماء أما الضعيفة فجزئيا.",
        [
            ("ما درجة حموضة الأحماض؟", "أقل من سبعة."),
            ("ما نواتج تعادل الحمض والقلوي؟", "ملح وماء."),
            ("كيف يدل الكاشف العام على الحموضة؟", "بتغير لونه."),
            ("ما درجة حموضة المحلول المتعادل؟", "سبعة."),
            ("كيف تتأين الأحماض القوية؟", "تماما في الماء."),
        ],
    ),
    (
        "الجهاز الهضمي",
        "يكسر الهضم جزيئات الطعام الكبيرة إلى جزيئات صغيرة ذائبة. ويبدأ إنزيم الأميليز في اللعاب تكسير النشا إلى سكريات. وتهضم المعدة البروتين بالحمض وإنزيمات البروتييز. ويحدث معظم الامتصاص في الأمعاء الدقيقة التي تزيد الخملات مساحة سطحها.",
        [
            ("ماذا يكسر إنزيم الأميليز؟", "النشا إلى سكريات."),
            ("أين يحدث معظم الامتصاص؟", "في الأمعاء الدقيقة."),
            ("كيف تساعد الخملات على الامتصاص؟", "تزيد مساحة السطح."),
            ("بم تهضم المعدة البروتين؟", "بالحمض وإنزيمات البروتييز."),
            ("لماذا تكسر جزيئات الطعام؟", "لتصبح صغيرة وذائبة قابلة للامتصاص."),
        ],
    ),
    (
        "النظم البيئية",
        "الموطن هو مكان عيش الكائن، والجماعة الحيوية أفراد النوع الواحد فيه. وتصنع المنتجات غذاءها بالتمثيل الضوئي وتتغذى المستهلكات على كائنات أخرى. وتحلل البكتيريا المواد الميتة وتعيد العناصر الغذائية. وقد يؤثر اختفاء نوع واحد في الشبكة الغذائية كلها.",
        [
            ("ما الموطن؟", "مكان عيش الكائن."),
            ("كيف تصنع المنتجات غذاءها؟", "بالتمثيل الضوئي."),
            ("ماذا تفعل البكتيريا بالمواد الميتة؟", "تحللها وتعيد العناصر الغذائية."),
            ("على ماذا تتغذى المستهلكات؟", "على كائنات أخرى."),
            ("لماذا يؤثر اختفاء نوع واحد؟", "قد يؤثر في الشبكة الغذائية كلها."),
        ],
    ),
    (
        "الموجات",
        "تنقل الموجات الطاقة دون نقل المادة. والطول الموجي هو المسافة بين قمتين متتاليتين، ويقاس التردد بالهرتز. ويحتاج الصوت إلى وسط لينتقل أما الضوء فينتقل في الفراغ. وترتبط سعة الموجة بشدة الصوت وسطوع الضوء.",
        [
            ("ماذا تنقل الموجات؟", "الطاقة دون المادة."),
            ("بم يقاس التردد؟", "بالهرتز."),
            ("أي الموجات تنتقل في الفراغ؟", "الضوء."),
            ("ما الطول الموجي؟", "المسافة بين قمتين متتاليتين."),
            ("بم ترتبط سعة موجة الصوت؟", "بشدة الصوت."),
        ],
    ),
]

# Near-miss unanswerable: on-topic science questions adjacent to corpus
# topics whose specific answer is stated in no passage (verified by
# term/entity search across all 40 passages, EN and AR, 2026-12-28).
UNANSWERABLE_EN = [
    "At what light intensity in lux does the rate of photosynthesis stop increasing?",
    "How many ATP molecules are produced from one glucose molecule in aerobic respiration?",
    "What percentage of Earth's water is stored as groundwater?",
    "What is the gravitational field strength on Mars in newtons per kilogram?",
    "What is the resistance in ohms of a typical household light bulb?",
    "How many neutrons does a carbon-14 atom have?",
    "What is the pH of lemon juice?",
    "How long is the human small intestine in metres?",
    "How many species live in the Amazon rainforest?",
    "What is the speed of sound in air in metres per second?",
    "At what temperature does iron lose its magnetism?",
    "How many elements are there in the periodic table?",
    "How far is the Moon from Earth in kilometres?",
    "What is the thermal conductivity of copper?",
    "How many litres of blood does the heart pump per minute?",
    "What percentage of a leaf's mass is magnesium?",
    "Which catalyst is used in the Haber process?",
    "At what temperature does water boil on top of Mount Everest?",
    "How many genes are there in the human genome?",
    "What percentage of the world's electricity comes from solar power?",
]
UNANSWERABLE_AR = [
    "عند أي شدة ضوء باللوكس تتوقف زيادة سرعة التمثيل الضوئي؟",
    "كم عدد جزيئات الطاقة الناتجة عن التنفس الهوائي من جزيء جلوكوز واحد؟",
    "ما شدة جاذبية المريخ بالنيوتن لكل كيلوجرام؟",
    "ما درجة حموضة عصير الليمون؟",
    "كم طول الأمعاء الدقيقة عند الإنسان بالمتر؟",
    "ما سرعة الصوت في الهواء بالمتر لكل ثانية؟",
    "كم عدد العناصر في الجدول الدوري؟",
    "كم تبعد القمر عن الأرض بالكيلومتر؟",
    "كم لترا من الدم يضخه القلب في الدقيقة الواحدة؟",
    "كم عدد الجينات في الجينوم البشري؟",
]
