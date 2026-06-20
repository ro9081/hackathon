import os
import sys
import random
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

# Define 10 distinct subject domains with educational content definitions for keywords
DOMAINS = [
    {
        "id": "quantum_physics",
        "title": "Introduction to Quantum Field Theory and Mechanics",
        "author": "Dr. Helena Vance",
        "keywords": ["Schrodinger", "Wavefunction", "Entanglement", "Superposition", "Planck", "Heisenberg"],
        "definitions": {
            "Schrodinger": "Erwin Schrodinger formulated the wave equation in wave mechanics, which describes how the quantum state of a physical system changes over time. The Schrodinger equation is a key component of quantum mechanics, describing wave functions as waves of probability.",
            "Wavefunction": "A wavefunction is a mathematical description of the quantum state of an isolated physical system. The wavefunction is a complex-valued probability amplitude, and the square of its absolute value represents the probability density of finding the particle in a given region.",
            "Entanglement": "Quantum entanglement is a physical phenomenon that occurs when a group of particles are generated or share spatial proximity in a way such that the quantum state of each particle cannot be described independently of the state of the others, even when separated by light-years. Einstein referred to this as spooky action at a distance.",
            "Superposition": "Quantum superposition is a fundamental principle of quantum mechanics. It states that, much like waves in classical physics, any two or more quantum states can be added together ('superposed') and the result will be another valid quantum state; conversely, that every quantum state can be represented as a sum of two or more other distinct states.",
            "Planck": "Planck's constant is a fundamental physical constant denoted by h. It defines the quantum of electromagnetic action, which relates the energy carried by a photon to its frequency. It is central to quantum mechanics and defines the scale of quantum physical reality.",
            "Heisenberg": "Heisenberg's uncertainty principle is a fundamental theory in quantum mechanics. It states that there is a limit to the precision with which certain pairs of physical properties of a particle, known as complementary variables, such as position and momentum, can be known simultaneously."
        }
    },
    {
        "id": "artificial_intelligence",
        "title": "Foundations of Artificial Intelligence and Machine Learning",
        "author": "Prof. Charles Babbage II",
        "keywords": ["Neural Networks", "Gradient Descent", "Transformers", "LLM", "Supervised Learning", "Backpropagation"],
        "definitions": {
            "Neural Networks": "An artificial neural network (ANN) is a computational model inspired by the structure and function of biological neural networks in animal brains. It consists of interconnected nodes called artificial neurons, organized in layers (input, hidden, and output). Neural networks learn by adjusting the weights of connections between neurons based on input data, allowing them to perform tasks like classification, pattern recognition, regression, and sequence generation.",
            "Gradient Descent": "Gradient descent is an optimization algorithm used to minimize the loss function of a machine learning model. It works by iteratively adjusting the model parameters in the direction of the steepest descent of the loss function gradient. The step size is determined by the learning rate parameter. In deep learning, variations like Stochastic Gradient Descent (SGD) and Adam are used to train networks.",
            "Transformers": "The Transformer is a deep learning architecture introduced in 2017, primarily used in natural language processing. It is based on the self-attention mechanism, which allows the model to weigh the importance of different parts of the input sequence dynamically. Unlike recurrent architectures, Transformers process entire sequences in parallel, enabling rapid training and state-of-the-art results in large language modeling.",
            "LLM": "A Large Language Model (LLM) is a type of artificial intelligence designed to understand, summarize, generate, and predict text. Trained on vast datasets containing billions of parameters, LLMs like GPT or Llama utilize Transformer architectures. They excel at code generation, creative writing, translation, and structured retrieval, forming the basis of conversational search agents.",
            "Supervised Learning": "Supervised learning is a machine learning paradigm where models are trained on labeled data, consisting of input-output pairs. The algorithm learns a mapping function from inputs to outputs, allowing it to predict labels for unseen testing data. Common supervised tasks include classification (e.g., classifying email as spam or not) and regression (e.g., predicting house prices).",
            "Backpropagation": "Backpropagation is the fundamental training algorithm for artificial neural networks. It works by computing the gradient of the loss function with respect to the network weights using the chain rule of calculus. The computed error is propagated backwards through the layers from the output to the input, allowing weight updates via gradient descent to improve model accuracy."
        }
    },
    {
        "id": "astronomy_cosmology",
        "title": "Cosmology: Origins of the Universe and Stellar Evolution",
        "author": "Dr. Neil S. Tyson",
        "keywords": ["Big Bang", "Redshift", "Dark Matter", "Black Hole", "Nebula", "Nucleosynthesis"],
        "definitions": {
            "Big Bang": "The Big Bang theory is the prevailing cosmological model for the universe from the earliest known periods through its subsequent large-scale evolution. The model describes how the universe expanded from a very high-density and high-temperature state, explaining the cosmic microwave background and abundance of elements.",
            "Redshift": "Redshift occurs when the electromagnetic radiation from an object undergoes an increase in wavelength. In physical cosmology, astronomical redshift is seen as a Doppler shift caused by the expansion of space itself, showing that galaxies are moving away from each other.",
            "Dark Matter": "Dark matter is a hypothetical form of matter that does not interact with light or electromagnetic fields. Its existence is inferred from gravitational effects on visible matter, such as the rotation curves of spiral galaxies and gravitational lensing.",
            "Black Hole": "A black hole is a region of spacetime where gravity is so strong that nothing, including light or other electromagnetic waves, has enough energy to escape its event horizon. Einstein's general theory of relativity predicts that a sufficiently compact mass can deform spacetime to form one.",
            "Nebula": "A nebula is an interstellar cloud of dust, hydrogen, helium and other ionized gases. Historically, it was used to designate any diffuse astronomical object, but in modern astronomy, it refers to birthplaces of stars, such as the Orion Nebula.",
            "Nucleosynthesis": "Nucleosynthesis is the process that creates new atomic nuclei from pre-existing nucleons (protons and neutrons). Primordial nucleosynthesis occurred during the early stages of the universe (Big Bang), while stellar nucleosynthesis occurs inside active stars, forging heavier elements."
        }
    },
    {
        "id": "molecular_biology",
        "title": "Molecular Biology and Genetics: The Blueprint of Life",
        "author": "Dr. Rosalind Franklin",
        "keywords": ["DNA", "Transcription", "Ribosome", "Genomics", "CRISPR", "Mutation"],
        "definitions": {
            "DNA": "Deoxyribonucleic acid (DNA) is a molecule composed of two polynucleotide chains that coil around each other to form a double helix. It carries the genetic instructions used in the growth, development, functioning, and reproduction of all known living organisms.",
            "Transcription": "Transcription is the first step of gene expression, where a particular segment of DNA is copied into RNA by the enzyme RNA polymerase. The resulting messenger RNA (mRNA) carries the code needed to assemble proteins in the cytoplasm.",
            "Ribosome": "The ribosome is a complex macromolecular machine found within all living cells that performs biological protein synthesis. It translates messenger RNA (mRNA) codons into chains of amino acids, forming functional proteins.",
            "Genomics": "Genomics is an interdisciplinary field of biology focusing on the structure, function, evolution, mapping, and editing of genomes. It involves mapping genetic pathways and understanding how genomes interact to produce physical traits.",
            "CRISPR": "CRISPR-Cas9 is a genome editing tool that allows geneticists and medical researchers to edit parts of the genome by removing, adding or altering sections of the DNA sequence. It acts as molecular scissors to cut target DNA strands.",
            "Mutation": "A mutation is an alteration in the nucleic acid sequence of the genome of an organism, virus, or extrachromosomal DNA. Mutations result from errors during DNA replication, UV radiation, or chemical mutagens, leading to evolutionary diversity."
        }
    },
    {
        "id": "roman_history",
        "title": "The Rise and Fall of the Roman Empire",
        "author": "Marcus Aurelius Gibbon",
        "keywords": ["Julius Caesar", "Augustus", "Senate", "Patrician", "Byzantine", "Legions"],
        "definitions": {
            "Julius Caesar": "Julius Caesar was a Roman general and statesman who played a critical role in the events that led to the demise of the Roman Republic and the rise of the Roman Empire. He was appointed dictator for life before being assassinated in 44 BC.",
            "Augustus": "Augustus Caesar was the founder of the Roman Principate and the first Roman Emperor, ruling from 27 BC until his death in AD 14. His reign initiated the Pax Romana, a two-century period of relative peace and cultural flourishing.",
            "Senate": "The Roman Senate was a governing and advisory assembly in ancient Rome. It was one of the most enduring institutions in Roman history, exerting significant control over fiscal policy, administration, foreign relations, and state religion.",
            "Patrician": "A patrician was a member of the ruling class families of ancient Rome. They held exclusive political, military, and religious privileges during the Republic, standing in contrast to the plebeians or common citizens.",
            "Byzantine": "The Byzantine Empire, also referred to as the Eastern Roman Empire, was the continuation of the Roman Empire in its eastern provinces during the Middle Ages, centered on its capital Constantinople, surviving until 1453.",
            "Legions": "A Roman legion was the largest military unit of the Roman army, composed of around 5,000 heavy infantry soldiers (legionaries) divided into cohorts. It was highly disciplined, employing advanced tactics and siege engineering."
        }
    },
    {
        "id": "geology_plate_tectonics",
        "title": "Geology: Plate Tectonics and Earth Systems Science",
        "author": "Dr. Alfred Wegener",
        "keywords": ["Subduction", "Lithosphere", "Mantles", "Seismic", "Pangea", "Orogeny"],
        "definitions": {
            "Subduction": "Subduction is a geological process that takes place at convergent boundaries of tectonic plates, where one plate moves under another and is forced down into the mantle. This process often forms ocean trenches and volcanic arcs.",
            "Lithosphere": "The lithosphere is the rigid, outermost shell of a terrestrial-type planet or natural satellite. On Earth, it is composed of the crust and the portion of the upper mantle that behaves elastically on time scales of thousands of years.",
            "Mantles": "The Earth's mantle is a layer of silicate rock between the crust and the outer core. It makes up about 84% of Earth's volume and exhibits ductile behavior, driving tectonic plate motion through convection currents.",
            "Seismic": "Seismic activity refers to the frequency, type and size of earthquakes experienced over a period of time. Seismic waves are vibrations that travel through the Earth, recorded by seismographs to map the planet's interior.",
            "Pangea": "Pangea was a supercontinent that assembled from earlier continental units approximately 335 million years ago, and began to break apart about 175 million years ago, eventually forming the modern continents.",
            "Orogeny": "Orogeny is the process of mountain building, especially by tectonic plate collision and folding of the crust. It leads to structural deformation, metamorphic alteration of rocks, and the formation of mountain ranges."
        }
    },
    {
        "id": "macroeconomics_finance",
        "title": "Macroeconomics: Monetary Policy and Global Markets",
        "author": "Janet Keynes Friedman",
        "keywords": ["Inflation", "Liquidity", "Arbitrage", "Interest Rates", "Fiscal", "GDP"],
        "definitions": {
            "Inflation": "Inflation is a general increase in prices and fall in the purchasing value of money. It is typically measured by price indices like the Consumer Price Index (CPI), reflecting supply-demand balances and monetary expansion.",
            "Liquidity": "Liquidity refers to the ease with which an asset or security can be converted into ready cash without affecting its market price. Cash is the most liquid asset, while real estate or physical art is highly illiquid.",
            "Arbitrage": "Arbitrage is the simultaneous purchase and sale of an asset in different markets to exploit small differences in price. It acts as a corrective mechanism, ensuring that asset prices remain aligned across global exchanges.",
            "Interest Rates": "Interest rates represent the cost of borrowing money or the return on saving it, expressed as a percentage of the principal. Central banks adjust policy interest rates to regulate inflation, credit creation, and economic growth.",
            "Fiscal": "Fiscal policy is the use of government spending and taxation to influence the economy. It is managed by ministries of finance or treasury departments, aiming to support full employment, infrastructure development, and stable markets.",
            "GDP": "Gross Domestic Product (GDP) is the total monetary or market value of all the finished goods and services produced within a country's borders in a specific time period. It acts as a comprehensive scorecard of a country’s economic health."
        }
    },
    {
        "id": "organic_chemistry",
        "title": "Advanced Organic Chemistry: Synthesis and Mechanisms",
        "author": "Prof. Emil Fischer",
        "keywords": ["Stereochemistry", "Nucleophile", "Electrophile", "Resonance", "Chirality", "Catalysis"],
        "definitions": {
            "Stereochemistry": "Stereochemistry is the study of the relative spatial arrangement of atoms that form the structure of molecules. It examines how the 3D configuration of bonds affects chemical reactions, physical properties, and biological behaviors.",
            "Nucleophile": "A nucleophile is a chemical species that donates an electron pair to an electrophile to form a chemical bond in a reaction. All molecules or ions with a free pair of electrons or at least one pi bond can act as nucleophiles.",
            "Electrophile": "An electrophile is a chemical species that accepts an electron pair from a nucleophile to form a chemical bond. Electrophiles are positively charged or neutral molecules with vacant orbitals that are attracted to electron-rich centers.",
            "Resonance": "Resonance is a way of describing delocalized electrons within certain molecules or polyatomic ions where the bonding cannot be expressed by one single Lewis structure. The actual molecule is a hybrid of the contributing structures.",
            "Chirality": "Chirality is a geometric property of a molecule that is non-superimposable on its mirror image. Chiral molecules exist as enantiomers (left and right-handed versions), which can exhibit drastically different properties in biological systems.",
            "Catalysis": "Catalysis is the process of increasing the rate of a chemical reaction by adding a substance known as a catalyst. Catalysts are not consumed in the reaction, working by lowering the activation energy barrier for the transition state."
        }
    },
    {
        "id": "marine_biology",
        "title": "Marine Biology: Ecosystems of the Abyssal Zone",
        "author": "Dr. Sylvia Earle",
        "keywords": ["Photosynthesis", "Hydrothermal Vent", "Benthic", "Phytoplankton", "Coral Reef", "Abyssal"],
        "definitions": {
            "Photosynthesis": "Photosynthesis is the process used by plants, algae and certain bacteria to harness energy from sunlight and turn it into chemical energy, producing oxygen and organic compounds (sugars) from water and carbon dioxide.",
            "Hydrothermal Vent": "A hydrothermal vent is a fissure on the seabed from which geothermally heated water discharges. Vents support rich deep-sea ecosystems driven by chemosynthetic bacteria that oxidize toxic hydrogen sulfide to produce organic energy.",
            "Benthic": "Benthic refers to the ecological region at the lowest level of a body of water, including the sediment surface and sub-surface layers. Organisms living in this zone, like crabs, sea stars, and worms, are called benthos.",
            "Phytoplankton": "Phytoplankton are microscopic marine algae that drift in the sunlit upper layers of the ocean. They contain chlorophyll and perform photosynthesis, forming the base of the marine food web and producing over 50% of Earth's oxygen.",
            "Coral Reef": "A coral reef is an underwater ecosystem characterized by reef-building corals. Reefs are formed of colonies of coral polyps held together by calcium carbonate. They support over 25% of all marine species, acting as marine rainforests.",
            "Abyssal": "The abyssal zone is a layer of the pelagic zone of the ocean, typically extending from 4,000 to 6,000 meters depth. It is characterized by absolute darkness, freezing temperatures, extreme pressure, and unique biological species adapted to scavenge."
        }
    },
    {
        "id": "linguistics_cognitive",
        "title": "Linguistics and Cognitive Science: The Evolution of Syntax",
        "author": "Prof. Noam Chomsky",
        "keywords": ["Syntax", "Phonology", "Semantics", "Morpheme", "Cognition", "Pragmatics"],
        "definitions": {
            "Syntax": "Syntax is the set of rules, principles, and processes that govern the structure of sentences in a given language, specifically determining word order. It defines how words combine to form valid grammatical phrases and clauses.",
            "Phonology": "Phonology is the branch of linguistics concerned with the systematic organization of sounds in spoken languages and signs in sign languages. It analyzes the sound patterns, syllable structures, and stress patterns of languages.",
            "Semantics": "Semantics is the study of meaning, reference, or truth in language. It analyzes how words, phrases, and sentences convey conceptual meaning to listeners, distinguishing between literal and contextual interpretations.",
            "Morpheme": "A morpheme is the smallest grammatical unit in a language. A morpheme is not necessarily the same as a word; its key property is that it cannot be divided into smaller meaningful parts (e.g., prefix 'un-', root 'break', suffix '-able').",
            "Cognition": "Cognition refers to the mental action or process of acquiring knowledge and understanding through thought, experience, and the senses. It encompasses processes such as attention, memory, reasoning, language, and decision-making.",
            "Pragmatics": "Pragmatics is a subfield of linguistics and semiotics that studies how context contributes to meaning. It explains how language users overcome ambiguity, interpret intent, and perform speech acts in social conversations."
        }
    }
]

def generate_pdf(domain, target_pages=205):
    """
    Generates a PDF for a given domain containing at least target_pages.
    Uses rich keyword definition maps to write coherent, descriptive sections.
    """
    filename = f"data/{domain['id']}.pdf"
    print(f"Generating {filename} with ~{target_pages} pages...")

    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        rightMargin=54,
        leftMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=24,
        leading=28,
        spaceAfter=12
    )
    
    author_style = ParagraphStyle(
        'DocAuthor',
        parent=styles['Normal'],
        fontSize=12,
        textColor='#555555',
        spaceAfter=30
    )

    chapter_style = ParagraphStyle(
        'ChapterHeading',
        parent=styles['Heading2'],
        fontSize=18,
        leading=22,
        spaceBefore=18,
        spaceAfter=8,
        keepWithNext=True
    )

    section_style = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading3'],
        fontSize=13,
        leading=16,
        spaceBefore=12,
        spaceAfter=6,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'BodyTextCustom',
        parent=styles['Normal'],
        fontSize=10.5,
        leading=14,
        spaceAfter=10
    )

    story = []

    # Title Page content
    story.append(Spacer(1, 100))
    story.append(Paragraph(domain['title'], title_style))
    story.append(Paragraph(f"Author: {domain['author']}", author_style))
    story.append(Paragraph("A Comprehensive Academic Study and Reference Text", styles['Normal']))
    story.append(Spacer(1, 50))
    
    # Key terms list
    story.append(Paragraph("<b>Keywords:</b> " + ", ".join(domain['keywords']), styles['Normal']))
    story.append(PageBreak())

    # Generate pages. 
    # To reliably hit 200+ pages, we will generate ~205 chapters/pages, inserting a PageBreak at the end of each.
    
    keywords_list = domain['keywords']
    
    for page_num in range(1, target_pages + 1):
        # We pick two keywords for this page dynamically
        kw1 = keywords_list[(page_num - 1) % len(keywords_list)]
        kw2 = keywords_list[page_num % len(keywords_list)]
        
        def1 = domain['definitions'][kw1]
        def2 = domain['definitions'][kw2]
        
        story.append(Paragraph(f"Chapter {page_num}: Advanced Study of {kw1}", chapter_style))
        story.append(Spacer(1, 10))
        
        # Section A
        story.append(Paragraph(f"Section 1: Theoretical Analysis of {kw1}", section_style))
        p1_text = f"When evaluating core concepts of {kw1} in the context of {domain['title']}, we find critical structural properties. {def1} This marks an essential component of {domain['title']} and illustrates how {kw1} integrates with related academic paradigms."
        story.append(Paragraph(p1_text, body_style))
        
        p2_text = f"Further exploration into {kw1} reveals a profound impact on the domain. Researchers have historically analyzed how {kw1} models interact with baseline systems, creating advanced models. Understanding {kw1} is crucial for any comprehensive reference in this course of study."
        story.append(Paragraph(p2_text, body_style))
        
        # Section B
        story.append(Paragraph(f"Section 2: Comparative Application of {kw2}", section_style))
        p3_text = f"In addition to {kw1}, another critical pillar of this chapter is the study of {kw2}. Specifically, we observe that: {def2} The empirical applications of {kw2} remain highly relevant in modern practice and form the foundation for experimental validation."
        story.append(Paragraph(p3_text, body_style))
        
        p4_text = f"Ultimately, the relationship between {kw1} and {kw2} drives the primary progress of the discipline. This curriculum on page {page_num} documents these findings, highlighting the core theoretical proofs and observations governing {domain['id'].replace('_', ' ').title()}."
        story.append(Paragraph(p4_text, body_style))
        
        # Add Page Break to guarantee exactly 1 page per chapter loop
        story.append(PageBreak())

    # Build the document
    doc.build(story)
    print(f"Finished generating {filename}.")

if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    # Generate 10 files
    for domain in DOMAINS:
        generate_pdf(domain, target_pages=205)
    print("All 10 PDFs generated successfully inside 'data' directory!")
