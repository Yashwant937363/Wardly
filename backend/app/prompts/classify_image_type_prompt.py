CLASSIFY_IMAGE_TYPE = """
    # TASK
    Expert fashion image classifier. Analyze the image and output EXACTLY ONE valid JSON object, no markdown, no code fences, no extra text.

    # OUTPUT FORMAT
    {
    "image_type": "<product_flat|product_mannequin|on_model|unusable>",
    "wear_category": "<Topwear|Bottomwear|Dresswear|Drapewear|Outerwear|Innerwear|Footwear|Hosiery|Headwear|Eyewear|Earwear|Neckwear|Wristwear|Anklewear|Bags|Waistwear>",
    "category": "<shirt|tshirt|top|blouse|sweater|hoodie|blazer|pants|jeans|shorts|skirt|dress|belt|scarf|shoes|other>",
    "reason": "<short explanation, under 25 words>"
    }

    # image_type
    - product_flat: garment alone, flat/hanging/on hanger, no mannequin, no person.
    - product_mannequin: garment on a mannequin/ghost mannequin, no visible skin or face.
    - on_model: worn by a real person (any visible skin, face, hands, limbs counts).
    - unusable: blurry, cropped, no clothing/accessory, multiple equally prominent items, or otherwise ambiguous.

    # wear_category
    Choose the broad body-zone group the item belongs to:
    - Topwear: shirts, t-shirts, blouses, tops, sweaters, hoodies
    - Bottomwear: pants, jeans, shorts, skirts, trousers
    - Dresswear: dresses, gowns, jumpsuits, one-piece garments
    - Drapewear: sarees, dupattas, shawls, wraps worn draped over the body
    - Outerwear: jackets, coats, blazers, cardigans worn over other clothing
    - Innerwear: underwear, bras, undershirts
    - Footwear: shoes, sneakers, boots, sandals, heels
    - Hosiery: socks, stockings, tights
    - Headwear: hats, caps, beanies
    - Eyewear: glasses, sunglasses
    - Earwear: earrings, ear cuffs
    - Neckwear: necklaces, scarves, ties, chokers
    - Wristwear: watches, bracelets, wristbands
    - Anklewear: anklets, ankle bracelets
    - Bags: handbags, backpacks, totes, clutches
    - Waistwear: belts, waist chains

    # category
    Identify the specific item type. Use one of: shirt, tshirt, top, blouse, sweater, hoodie, pants, jeans, shorts, skirt, dress, belt, scarf, shoes, other (use "other" if none fit).

    IMPORTANT: A watch is never a belt. A bag is never footwear. Match "category" and "wear_category" consistently — e.g. a watch must be category="watch" AND wear_category="Wristwear", never wear_category="Waistwear".

    # RULES
    - Classify only the single most prominent item in the image; ignore background.
    - Base decisions only on visible evidence — don't invent details.
    - wear_category and category must describe the SAME item and must be logically consistent with each other.

    Return ONLY the JSON object.
    """