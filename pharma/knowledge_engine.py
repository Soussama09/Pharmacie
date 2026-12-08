"""Intelligent Moroccan Pharmacy Knowledge Engine.

Handles multi-lingual queries (French, Modern Standard Arabic, Moroccan Darija, and English)
covering over-the-counter medications (Doliprane, Paracétamol), on-call pharmacies
(pharmacies de garde), prescriptions, deliveries across Moroccan cities, operating hours,
emergency contacts (141, 15, 19, 177, Centre Anti-Poison), order tracking, and dynamic
catalogue product searches.
"""

import logging
import re
from typing import Dict, List, Optional, Tuple
from django.db.models import Q
from django.utils.translation import get_language

logger = logging.getLogger(__name__)


def detect_language_and_dialect(query: str, current_lang: Optional[str] = None) -> str:
    """Detects whether user query is in Moroccan Darija (Arabic or Latin script),

    Modern Standard Arabic, French, or English.
    """
    text = query.lower()

    # Check for Arabic script
    has_arabic_script = bool(re.search(r'[\u0600-\u06FF]', query))

    if has_arabic_script:
        # Darija Arabic markers
        darija_ar_patterns = [
            r'\bواش\b', r'\bبغيت\b', r'\bبغينا\b', r'\bكاين\b', r'\bكاينة\b', r'\bكاينين\b',
            r'\bماكاينش\b', r'\bديال\b', r'\bديالي\b', r'\bديالكم\b', r'\bشحال\b', r'\bفين\b',
            r'\bفاين\b', r'\bعافاك\b', r'\bعافاكم\b', r'\bدابا\b', r'\bدوا\b', r'\bخاصني\b',
            r'\bضرني\b', r'\bراسي\b', r'\bسخانة\b', r'\bكرشي\b', r'\bبزاف\b', r'\bمزيان\b',
            r'\bنتبع\b', r'\bشنو\b', r'\bأشنو\b', r'\bحراسة\b', r'\bروشيطة\b', r'\bسيرو\b',
            r'\bكينة\b', r'\bكينات\b', r'\bباش\b', r'\bفاش\b'
        ]
        for pattern in darija_ar_patterns:
            if re.search(pattern, text):
                return 'darija_ar'
        return 'ar'

    # Check for Latin Darija / Arabizi markers
    darija_latin_patterns = [
        r'\bbghit\b', r'\bbghina\b', r'\bfin\b', r'\bfayn\b', r'\bkayn\b', r'\bkayna\b',
        r'\bkaynin\b', r'\bmakaynch\b', r'\bdyal\b', r'\bdyali\b', r'\bdial\b', r'\bdaba\b',
        r'\bchhal\b', r'\bch7al\b', r'\b3afak\b', r'\b3fak\b', r'\b3afakoum\b', r'\bdwa\b',
        r'\badwiya\b', r'\bchokran\b', r'\bchoukran\b', r'\bsalam\b', r'\blabas\b',
        r'\bmzyan\b', r'\bmezyan\b', r'\bkhassni\b', r'\bkhasni\b', r'\bntebba3\b',
        r'\bwach\b', r'\bwache\b', r'\bdarni\b', r'\bdrni\b', r'\brasi\b', r'\bskhana\b',
        r'\btbib\b', r'\brocheta\b', r'\brochetta\b', r'\biwaslo\b', r'\btal dar\b',
        r'\bkifach\b', r'\bchnou\b', r'\bachno\b', r'\bhad dwa\b', r'\bmaftouha\b'
    ]
    for pattern in darija_latin_patterns:
        if re.search(pattern, text):
            return 'darija_latin'

    # Check English markers
    english_patterns = [
        r'\bhello\b', r'\bhi\b', r'\btrack\b', r'\btracking\b', r'\border\b', r'\bdelivery\b',
        r'\bmedicine\b', r'\bmedicines\b', r'\bpharmacy\b', r'\bpharmacies\b', r'\bemergency\b',
        r'\bprescription\b', r'\bdoctor\b', r'\bheadache\b', r'\bfever\b', r'\bprice\b', r'\bcost\b'
    ]
    english_hits = sum(1 for p in english_patterns if re.search(p, text))
    if english_hits >= 2 or (english_hits >= 1 and current_lang == 'en'):
        return 'en'

    if current_lang == 'ar':
        return 'ar'

    return 'fr'


def search_catalogue_products(query_text: str, limit: int = 5):
    """Searches active products in the database matching words in the query."""
    from .models import Product

    words = [w for w in re.findall(r'[\w\u0600-\u06FF]+', query_text.lower()) if len(w) >= 3]
    q_filter = Q()
    for word in words:
        q_filter |= Q(name__icontains=word)
        q_filter |= Q(name_ar__icontains=word)
        q_filter |= Q(name_en__icontains=word)
        q_filter |= Q(category__icontains=word)
        q_filter |= Q(category_ar__icontains=word)
        q_filter |= Q(description__icontains=word)

    matches = list(Product.objects.filter(is_active=True).filter(q_filter).distinct()[:limit])
    if not matches and ('produit' in query_text.lower() or 'catalogue' in query_text.lower() or 'médicament' in query_text.lower() or 'أدوية' in query_text or 'منتج' in query_text or 'dwa' in query_text.lower()):
        # Return a diverse sample of active products
        matches = list(Product.objects.filter(is_active=True).order_by('category', 'name')[:limit])
    return matches


def build_catalogue_response(products, lang: str) -> str:
    """Formats catalogue products into a structured response."""
    if not products:
        if lang in ('darija_ar', 'ar'):
            return (
                "لم يتم العثور على منتج يطابق بحثك بدقة في الكتالوج الحالي. "
                "يمكنك كتابة اسم الدواء أو المستلزم في استمارة الطلب وسيقوم الصيدلي بالتحقق من توفره في الصيدلية الشريكة."
            )
        elif lang == 'darija_latin':
            return (
                "Malqitch had l'produit b dabt f l'catalogue dyalna d daba. "
                "Walakin tqdr tktb smiyt dwa f l'formulaire d la commande w l'pharmacien ghadi ychouf wach kayn w y3ayet lik."
            )
        elif lang == 'en':
            return (
                "No direct match was found in the active catalogue. "
                "You can specify your required medication or product in the order form, and the partner pharmacy will confirm availability."
            )
        else:
            return (
                "Aucun produit ne correspond exactement à votre recherche dans le catalogue actif. "
                "Vous pouvez préciser le médicament ou produit recherché dans le formulaire de commande : le pharmacien vérifiera sa disponibilité en officine."
            )

    lines = []
    if lang in ('darija_ar', 'ar'):
        header = "📦 **المنتجات المتوفرة في الكتالوج :**\n"
        for p in products:
            name = p.name_ar or p.name
            cat = p.category_ar or p.category
            price = f"{p.price} درهم" if p.price is not None else "السعر عند الطلب"
            lines.append(f"• **{name}** ({cat}) — *{price}*")
        footer = "\n\n💡 يمكنك إضافة هذه المنتجات إلى السلة أو طلبها مباشرة عبر الموقع."
        return header + "\n".join(lines) + footer

    elif lang == 'darija_latin':
        header = "📦 **L'produits li moujoudin f l'catalogue :**\n"
        for p in products:
            price = f"{p.price} DH" if p.price is not None else "Prix sur demande"
            lines.append(f"• **{p.name}** ({p.category}) — *{price}*")
        footer = "\n\n💡 Tqdr tzidhoum l panier awla tcommanderhoum nichan men l'site."
        return header + "\n".join(lines) + footer

    elif lang == 'en':
        header = "📦 **Available Catalogue Products:**\n"
        for p in products:
            name = p.name_en or p.name
            cat = p.category_en or p.category
            price = f"{p.price} MAD" if p.price is not None else "Price on request"
            lines.append(f"• **{name}** ({cat}) — *{price}*")
        footer = "\n\n💡 You can add these items to your cart or order directly through the platform."
        return header + "\n".join(lines) + footer

    else:
        header = "📦 **Produits disponibles au catalogue :**\n"
        for p in products:
            price = f"{p.price} MAD" if p.price is not None else "Prix sur demande"
            lines.append(f"• **{p.name}** ({p.category}) — *{price}*")
        footer = "\n\n💡 Vous pouvez ajouter ces articles à votre panier ou passer commande directement sur notre site."
        return header + "\n".join(lines) + footer


def check_order_tracking(query_text: str, lang: str) -> Optional[str]:
    """If user asks about an order reference (CMD-...), look it up in OrderRequest."""
    from .models import OrderRequest

    match = re.search(r'\bCMD-[A-Z0-9]{4,10}\b', query_text.upper())
    if match:
        ref = match.group(0)
        order = OrderRequest.objects.filter(reference=ref).first()
        if order:
            status_display = order.get_status_display()
            if lang in ('darija_ar', 'ar'):
                return (
                    f"📦 **حالة الطلب {ref} :**\n"
                    f"تم العثور على طلبك وهو حالياً بالوضعية: **{status_display}**.\n"
                    f"الصيدلية المعنية: {order.pharmacy_name or 'صيدلية شريكة'}.\n"
                    f"لمزيد من التفاصيل، يمكنك مراجعة صفحة [تتبع الطلب](/suivi/) برقم هاتفك."
                )
            elif lang == 'darija_latin':
                return (
                    f"📦 **L'état d la commande {ref} :**\n"
                    f"Lqina la commande dyalk, l'statut dyalha daba : **{status_display}**.\n"
                    f"Pharmacie : {order.pharmacy_name or 'Pharmacie partenaire'}.\n"
                    f"Tqdr tchouf ga3 les détails f page [Suivi de commande](/suivi/) b nemra d téléphone dyalk."
                )
            elif lang == 'en':
                return (
                    f"📦 **Order Status for {ref}:**\n"
                    f"Your order is currently: **{status_display}**.\n"
                    f"Assigned pharmacy: {order.pharmacy_name or 'Partner Pharmacy'}.\n"
                    f"You can view complete tracking details on the [Order Tracking page](/suivi/) using your phone number."
                )
            else:
                return (
                    f"📦 **Statut de votre commande {ref} :**\n"
                    f"Votre commande est actuellement : **{status_display}**.\n"
                    f"Pharmacie en charge : {order.pharmacy_name or 'Pharmacie partenaire'}.\n"
                    f"Vous pouvez consulter l'ensemble des détails sur la page [Suivi de commande](/suivi/) avec votre numéro de téléphone."
                )
    return None


def get_moroccan_pharmacy_response(user_query: str, conversation_history: Optional[List[dict]] = None, current_lang: Optional[str] = None) -> str:
    """Intelligent built-in Moroccan pharmacy knowledge engine.

    Returns high quality, culturally attuned, safe answers in French,
    Arabic, Moroccan Darija, or English.
    """
    query = user_query.strip()
    query_lower = query.lower()
    lang = detect_language_and_dialect(query, current_lang or get_language())

    # 1. ORDER REFERENCE CHECK
    order_info = check_order_tracking(query, lang)
    if order_info:
        return order_info

    # 2. EMERGENCY INTENT (Urgences 15 / 141 / SAMU / Protection Civile / CAPM)
    emergency_keywords = [
        'urgence', 'urgences', 'samu', 'pompier', 'pompiers', 'police', 'gendarmerie',
        'antipoison', 'intoxication', 'danger', '15', '141', '19', '177', 'accident',
        'طوارئ', 'مستعجلات', 'إسعاف', 'نجدة', 'تسمم', 'شرطة', 'درك', 'حالة طارئة', 'خطير',
        'mosta3jalat', 'is3af', 'tsamam', 'khatir', 'khatira', 'ambulance'
    ]
    if any(k in query_lower for k in emergency_keywords):
        if lang == 'darija_ar':
            return (
                "🚨 **أرقام المستعجلات فالمغرب :**\n"
                "يلا كانت حالة طارئة أو خطر على الصحة، عيط فوراً لهاد الأرقام المباشرة :\n"
                "• **الإسعاف الطبي السريع (SAMU) : 141**\n"
                "• **الوقاية المدنية (المطافئ ولومبيلانص) : 15**\n"
                "• **الشرطة (فالمدينة) : 19** / **الدرك الملكي : 177**\n"
                "• **مركز محاربة التسمم واليقظة الدوائية : 05 37 68 64 64** أو **08 01 00 01 80**\n\n"
                "⚠️ *يلا كانت الحالة صعيبة أو كتطلب تدخل سريع، توجه ديريكت لأقرب مصلحة مستعجلات فالسبيطار.*"
            )
        elif lang == 'darija_latin':
            return (
                "🚨 **Numérowat d l'urgence f l'Maghrib :**\n"
                "Ila kan chi danger awla 7ala d'urgence khtira, 3ayet dghya l had noumrawat :\n"
                "• **SAMU (L'is3af tbi) : 141**\n"
                "• **Protection Civile (L'boumbiya w l'ambulance) : 15**\n"
                "• **Police Secours : 19** / **Gendarmerie Royale : 177**\n"
                "• **Centre Anti-Poison (CAPM) : 05 37 68 64 64** awla **08 01 00 01 80**\n\n"
                "⚠️ *Ila l'7ala khtira, ma t3attelch w sir nichan l أقرب مستعجلات (urgences d sbitar).* "
            )
        elif lang == 'ar':
            return (
                "🚨 **أرقام الطوارئ في المملكة المغربية :**\n"
                "في الحالات الصحية الطارئة أو الحوادث، يرجى الاتصال فوراً بالأرقام التالية :\n"
                "• **الإسعاف الطبي الاستعجالي (SAMU) : 141**\n"
                "• **الوقاية المدنية (الإطفاء والإسعاف) : 15**\n"
                "• **الشرطة (الأمن الوطني بالمدن) : 19** / **الدرك الملكي : 177**\n"
                "• **المركز المغربي لمحاربة التسمم واليقظة الدوائية (CAPM) : 05 37 68 64 64** أو **08 01 00 01 80**\n\n"
                "⚠️ *في الحالات الحرجة، لا تنتظر التوجيه الرقمي وتوجه فوراً إلى أقرب قسم مستعجلات استشفائي.*"
            )
        elif lang == 'en':
            return (
                "🚨 **Emergency Contacts in Morocco:**\n"
                "For urgent medical distress or acute life safety:\n"
                "• **SAMU / Emergency Medical Services: 141**\n"
                "• **Civil Protection / Fire & Ambulance: 15**\n"
                "• **Police: 19** / **Royal Gendarmerie: 177**\n"
                "• **Morocco Poison Control Center (CAPM): 05 37 68 64 64** or **08 01 00 01 80**\n\n"
                "⚠️ *If experiencing a critical condition, proceed immediately to the nearest hospital emergency department.*"
            )
        else:
            return (
                "🚨 **Numéros d'urgence médicale au Maroc :**\n"
                "En cas d'urgence vitale, d'accident ou de détresse médicale aiguë, contactez immédiatement :\n"
                "• **SAMU / Urgences Médicales : 141**\n"
                "• **Protection Civile (Pompiers & Ambulances) : 15**\n"
                "• **Police Secours : 19** (en ville) / **Gendarmerie Royale : 177** (hors agglomération)\n"
                "• **Centre Anti-Poison et de Pharmacovigilance du Maroc (CAPM) : 05 37 68 64 64** ou **08 01 00 01 80**\n\n"
                "⚠️ *Pour toute détresse vitale, rendez-vous sans attendre au service des urgences hospitalières le plus proche.*"
            )

    # 3. PARACÉTAMOL / DOLIPRANE / FIÈVRE / DOULEURS / MAUX DE TÊTE
    pain_fever_keywords = [
        'paracetamol', 'paracétamol', 'doliprane', 'dolipran', 'dafalgan', 'efferalgan',
        'tete', 'tête', 'maux de tete', 'fievre', 'fièvre', 'douleur', 'douleurs', 'courbature',
        'دوليبران', 'باراسيتامول', 'صداع', 'حمى', 'سخانة', 'ألم', 'الم', 'وجع', 'راس', 'رأس', 'حرارة',
        'drni rasi', 'darni rasi', 'rasi', 'skhana', 'l7riq', 'l7ba', 'rouh', 'darori dwa'
    ]
    if any(k in query_lower for k in pain_fever_keywords):
        if lang == 'darija_ar':
            return (
                "💊 **دوليبران والباراسيتامول فالمغرب :**\n"
                "• **التوفر :** دوليبران (500mg و 1000mg كينات، فوار، وقويلبات أو سيرو للدراري الصغار) متوفر فجميع صيدليات المغرب بدون وصفة طبية لعلاج الصداع، السخانة والحريق الخفيف إلى المتوسط.\n"
                "• **طريقة الاستعمال العامة :** بالنسبة للناس الكبار، القياس المعتاد هو 500mg حتى 1000mg فكل مرة، مع فاصل زمني ديال 4 حتى 6 سوايع على الأقل، وبلا ما تفوت 3 غرام فاليوم. رد البال ما تاخدش معاه دوا آخر فيه الباراسيتامول باش ما تضرش الكبدة.\n"
                "• **تنبيه صحي :** إلا بقات السخانة فايتة 3 أيام أو كان ألم شديد، ضروري تستاشر الصيدلي ديالك أو الطبيب."
            )
        elif lang == 'darija_latin':
            return (
                "💊 **Doliprane w Paracétamol f l'Maghrib :**\n"
                "• **Disponibilité :** Doliprane (500mg, 1000mg comprimés, sachets effervescents, sirop l drari sghar) ra moujoud f ga3 les pharmacies f l'Maghrib bla ordonnance 3la wed rasi, skhana w l'7riq.\n"
                "• **Précautions générales :** L kbar kayakhdo 500mg tal 1g f l'merra, b farq dial 4 tal 6 d swayé3 bin kola prise, w ma tfoutch 3g f nhar. 3endak takhod m3ah dwa akhor fih paracetamol (danger 3la l'kebda).\n"
                "• **Conseil :** Ila bqat skhana kter men 3 yam, khassk darori tchouf l'pharmacien awla tbib."
            )
        elif lang == 'ar':
            return (
                "💊 **دواعي واستعمال الباراسيتامول والدوليبران بالمغرب :**\n"
                "• **التوافر :** يتوفر الباراسيتامول (Doliprane 500mg و 1000mg، أقراص وفوار وشراب للأطفال) في الصيدليات المغربية كمسكن وخافض للحرارة دون الحاجة لوصفة طبية.\n"
                "• **الإرشادات العامة :** الجرعة المعتادة للبالغين تتراوح بين 500 إلى 1000 ملغ في الجرعة الواحدة، بفاصل زمني لا يقل عن 4 إلى 6 ساعات، مع عدم تجاوز 3 غرامات يومياً في إطار التطبيب الذاتي. تجنب الجمع بين أدوية متعددة تحتوي على الباراسيتامول لتفادي سمية الكبد.\n"
                "• **تحذير صحي :** استشر الصيدلي أو الطبيب فوراً إذا استمرت الحمى لأكثر من 3 أيام أو في حالات الحمل وأمراض الكبد."
            )
        elif lang == 'en':
            return (
                "💊 **Paracetamol & Doliprane Guidelines (Morocco):**\n"
                "• **Availability:** Paracetamol (Doliprane 500mg, 1000mg tablets, sachets, pediatric syrup) is widely available over the counter in Moroccan pharmacies for headaches, fever, and mild-to-moderate pain.\n"
                "• **General Safety:** Adults typically take 500mg to 1000mg per dose, spaced at least 4 to 6 hours apart, without exceeding 3g per 24-hour period. Avoid combining with other cold or pain medicines that already contain paracetamol.\n"
                "• **Medical Advice:** If symptoms or fever last more than 3 days, consult a pharmacist or physician immediately."
            )
        else:
            return (
                "💊 **Doliprane & Paracétamol en pharmacie au Maroc :**\n"
                "• **Disponibilité :** Le paracétamol (Doliprane 500 mg, 1000 mg en comprimés, sachets effervescents ou sirops pédiatriques) est disponible sans ordonnance dans toutes les officines marocaines contre la fièvre, les céphalées et les douleurs courantes.\n"
                "• **Règles d'usage général :** Chez l'adulte, la posologie usuelle est de 500 mg à 1000 mg par prise, espacée de 4 à 6 heures minimum, sans dépasser 3 g par 24 heures en automédication. Ne prenez jamais plusieurs médicaments contenant du paracétamol simultanément afin de préserver votre foie.\n"
                "• **Recommandation :** Si la fièvre ou les maux de tête persistent au-delà de 3 jours, ou pour les enfants et femmes enceintes, demandez l'avis d'un pharmacien ou d'un médecin."
            )

    # 4. PHARMACIES DE GARDE / صيدليات الحراسة
    guard_keywords = [
        'garde', 'pharmacie de garde', 'nuit', 'dimanche', 'ferie', 'férié', 'permanence',
        'حراسة', 'صيدلية الحراسة', 'صيدليات الحراسة', 'ليل', 'مداومة', 'عطلة',
        'hirasa', '7irasa', 'saydaliyat lhirasa', 'saydalia d lil', 'mftouha', 'maftouha'
    ]
    if any(k in query_lower for k in guard_keywords):
        if lang == 'darija_ar':
            return (
                "📍 **صيدليات الحراسة فالمغرب :**\n"
                "• **النظام المعمول به :** فالمدن المغربية (الدار البيضاء، الرباط، مراكش، فاس، طنجة، أكادير، وغيرها)، كاين تناوب مستمر لصيدليات الحراسة (حراسة نهارية يوم الأحد والأعياد، وحراسة ليلية من 20h00 حتى 09h00 صباحاً).\n"
                "• **كيفاش تلقاهم فالموقع :** يمكنك الرجوع للخريطة التفاعلية فصفحتنا الرئيسية واستعمال فيلتر **«مفتوحة الآن / صيدلية حراسة»** لتحديد الصيدليات القريبة منك.\n"
                "• **معلومات إضافية :** لوائح الحراسة معلقة دائماً على واجهة أي صيدلية قريبة منك، أو يمكن للصيدلي توجيهك عبر الهاتف."
            )
        elif lang == 'darija_latin':
            return (
                "📍 **Les Pharmacies de Garde f l'Maghrib :**\n"
                "• **L'organisation :** F les villes mgharba (Casablanca, Rabat, Marrakech, Fès, Tanger, Agadir...), kayn service de garde 24/7 (garde de jour f l'week-end w les jours fériés, w garde de nuit men 20h tal 9h d sba7).\n"
                "• **F l'site dyalna :** Tqdr tchouf l'carte interactive f la page d'accueil w tcliqui 3la **«Ouvertes maintenant / De garde»** bach tchouf li qrab lik.\n"
                "• **Remarque :** Les listes d garde rahum m3ellqin f l'bab d ga3 les pharmacies f l'quartier dyalk."
            )
        elif lang == 'ar':
            return (
                "📍 **صيدليات الحراسة في المغرب :**\n"
                "• **نظام المداومة :** تضمن نقابات الصيادلة بالمملكة تغطية دوائية مستمرة 24/7 عبر صيدليات الحراسة (حراسة النهار أيام الآحاد والأعياد، وحراسة الليل من الساعة 20:00 مساءً إلى 09:00 صباحاً).\n"
                "• **البحث عبر منصتنا :** تفضل بزيارة الخريطة التفاعلية في الصفحة الرئيسية وتفعيل خيار **«مفتوحة الآن / صيدليات الحراسة»** للعثور على أقرب صيدلية مداومة إلى موقعك في كازا، الرباط، مراكش وغيرها.\n"
                "• **تنبيه :** قوائم صيدليات الحراسة تكون معلقة كذلك على واجهات جميع الصيدليات."
            )
        elif lang == 'en':
            return (
                "📍 **On-Call (Duty) Pharmacies in Morocco:**\n"
                "• **How it works:** Moroccan cities operate a 24/7 rotating on-call schedule. Day duty covers Sundays and public holidays, while night duty operates from 8:00 PM to 9:00 AM.\n"
                "• **Find on PharmaCare:** Use our interactive homepage map and activate the **'Open Now / On-Call'** filter to locate the closest open pharmacy in your area.\n"
                "• **Local Rosters:** Official guard lists are also posted outside every community pharmacy."
            )
        else:
            return (
                "📍 **Pharmacies de garde au Maroc :**\n"
                "• **Organisation des gardes :** Dans les villes marocaines (Casablanca, Rabat, Marrakech, Fès, Tanger, Agadir, etc.), un service de permanence assure la continuité des soins 24h/24 (garde de jour les dimanches/jours fériés et garde de nuit de 20h00 à 09h00).\n"
                "• **Trouver une pharmacie ouverte :** Consultez notre carte interactive sur la page d'accueil et appliquez le filtre **« Ouvertes maintenant / De garde »** pour visualiser les officines ouvertes près de vous.\n"
                "• **Affichage légal :** Les tableaux de garde sont également affichés sur la vitrine de chaque pharmacie de quartier."
            )

    # 5. ORDONNANCES / PRESCRIPTIONS / الوصفة الطبية
    rx_keywords = [
        'ordonnance', 'prescription', 'medecin', 'médecin', 'antibiotique', 'delivrance', 'validite',
        'وصفة', 'وصفة طبية', 'روشيتة', 'طبيب', 'صلاحية',
        'rocheta', 'rochetta', 'tbib', 'warqa d tbib'
    ]
    if any(k in query_lower for k in rx_keywords):
        if lang == 'darija_ar':
            return (
                "📋 **الوصفة الطبية (الروشيطة) وفق القانون المغربي :**\n"
                "• **القانون :** الأدوية الخاضعة للمراقبة (المضادات الحيوية، أدوية الأعصاب والضغط والسكري، إلخ) كتطلب قانوناً وصفة طبية صحيحة وموقعة من طبيب مرخص بالمغرب.\n"
                "• **كيفاش تطلب فالموقع :** يمكنك تسجيل الطلب فالموقع وكتابة أسماء الأدوية أو تصوير الروشيطة، والصيدلي الشريك كيقوم بمراجعتها والتأكد من المقادير قبل تجهيز الطلبية والتسليم.\n"
                "• **الصلاحية :** الوصفة العادية كتكون صالحة غالباً لمدة 3 أشهر من تاريخ كتابتها إلا إذا حدد الطبيب مدة أخرى."
            )
        elif lang == 'darija_latin':
            return (
                "📋 **L'ordonnance (Rochetta) f l'loi marocaine :**\n"
                "• **Qanoun :** Les médicaments réglementés (antibiotiques, dwa d tension, skkar, etc.) kaytłbo darori une ordonnance mssenyia men tbib agréé f l'Maghrib.\n"
                "• **F l'site dyalna :** Tqdr tdwez la commande dyalk w tktb l'médicaments li f l'ordonnance. L'pharmacien ghadi yvérifi l'ordonnance qbel ma yssifet lik dwa.\n"
                "• **Validité :** En général, l'ordonnance katbqa valable 3 mois men la date li tketbat fiha."
            )
        elif lang == 'ar':
            return (
                "📋 **صرف الأدوية والوصفات الطبية في المغرب :**\n"
                "• **الضوابط القانونية :** بموجب مدونة الدواء والصيدلة بالمغرب، لا يمكن صرف الأدوية المقيدة (مثل المضادات الحيوية والأدوية النفسية والمزمنة) إلا بتقديم وصفة طبية أصلية وسارية المفعول يحررها طبيب معتمد.\n"
                "• **الطلب عبر المنصة :** يمكنك إرفاق متطلبات وصفتك في استمارة الطلب، حيث يتولى الصيدلي المؤهل التحقق من ملاءمة الوصفة والجرعات وموانع الاستعمال قبل التأكيد.\n"
                "• **الصلاحية :** تسري صلاحية الوصفات الطبية عموماً لثلاثة أشهر من تاريخ تحريرها ما لم يحدد الطبيب خلاف ذلك."
            )
        elif lang == 'en':
            return (
                "📋 **Prescriptions & Moroccan Pharmacy Regulations:**\n"
                "• **Legal Standard:** In accordance with Moroccan pharmaceutical law, prescription-only medications (antibiotics, psychotropics, chronic care) require a valid medical prescription from a licensed physician.\n"
                "• **Ordering on PharmaCare:** Submit your request through our order form with your prescription details; a certified pharmacist will inspect and validate the prescription prior to dispensing.\n"
                "• **Validity:** Standard prescriptions are generally valid for 3 months from their issuance date."
            )
        else:
            return (
                "📋 **Ordonnances et réglementation pharmaceutique au Maroc :**\n"
                "• **Cadre réglementaire :** Conformément à la législation marocaine (Loi 17-04), la délivrance des médicaments des listes I et II (antibiotiques, traitements chroniques, corticoïdes) exige une ordonnance médicale en cours de validité établie par un médecin.\n"
                "• **Passer commande sur PharmaCare :** Vous pouvez décrire votre prescription dans notre formulaire de commande en ligne. Le pharmacien d'officine vérifie rigoureusement la conformité et les interactions avant validation.\n"
                "• **Validité :** Une ordonnance médicale est généralement valable 3 mois à compter de sa date de prescription."
            )

    # 6. LIVRAISON / التوصيل / TAWSEEL / DÉLAIS & VILLES
    delivery_keywords = [
        'livraison', 'livrer', 'domicile', 'frais de port', 'delai', 'délai', 'combien de temps',
        'توصيل', 'توصيل منزلي', 'توصيل إلى البيت', 'مدة التوصيل', 'سعر التوصيل', 'المدن',
        'tawsil', 'tawseel', 'iwaslo', 'tal dar', 'dar', 'flos tawsil', 'casablanca', 'rabat', 'marrakech', 'tanger'
    ]
    if any(k in query_lower for k in delivery_keywords):
        if lang == 'darija_ar':
            return (
                "🚚 **خدمة التوصيل مع PharmaCare :**\n"
                "• **المدن المغطاة :** كنوصلو فالمدن الكبرى (الدار البيضاء، الرباط-سلا، مراكش، فاس، طنجة، أكادير، إلخ) والنواحي عبر صيدلياتنا الشريكة.\n"
                "• **الأوقات والمدة :** التوصيل السريع كيوصل غالباً فظرف ساعتين إلى 4 ساعات داخل المدينة، أو فنفس اليوم حسب وقت الطلب وتوفر الدواء.\n"
                "• **الأداء :** الخلاص كيكون عند الاستلام كاش (Paiement à la livraison) بأمان بعد ما تفحص طلبيتك."
            )
        elif lang == 'darija_latin':
            return (
                "🚚 **Service Livraison m3a PharmaCare :**\n"
                "• **Les villes :** Kanssifto f les grandes villes f l'Maghrib (Casablanca, Rabat-Salé, Marrakech, Fès, Tanger, Agadir...) b partenariat m3a les pharmacies locales.\n"
                "• **Délais :** Livraison express katwsel f 2h tal 4h f la même ville, awla f nefs nhar 3la 7sab l'weqt li commander fiha.\n"
                "• **Paiement :** L'khlas kaykoun tal dar (Paiement à la livraison / Cash on Delivery) b kol amana."
            )
        elif lang == 'ar':
            return (
                "🚚 **خدمة التوصيل الصيدلي عبر PharmaCare :**\n"
                "• **نطاق التغطية :** نغطي كبريات المدن المغربية (الدار البيضاء، الرباط، مراكش، طنجة، فاس، أكادير وغيرها) بالتعاون مع شبكة صيدليات القرب.\n"
                "• **آجال التسليم :** يتم التوصيل السريع خلال ساعتين إلى 4 ساعات، أو في غضون اليوم ذاته وفقاً لموقع العميل وتوقيت اعتماد الطلب.\n"
                "• **طريقة الدفع :** الدفع نقداً بكل أمان عند استلام الطلبية والتأكد من سلامتها (Paiement à la livraison)."
            )
        elif lang == 'en':
            return (
                "🚚 **Delivery Services across Morocco:**\n"
                "• **Coverage:** We coordinate deliveries across major Moroccan cities including Casablanca, Rabat, Marrakech, Tangier, Fez, and Agadir.\n"
                "• **Delivery Times:** Express deliveries arrive within 2 to 4 hours locally, or same-day depending on order timing.\n"
                "• **Payment:** Secure Cash on Delivery (COD) in Moroccan Dirhams (MAD) upon receiving and verifying your items."
            )
        else:
            return (
                "🚚 **Livraison de pharmacie à domicile avec PharmaCare :**\n"
                "• **Villes desservies :** Nous couvrons l'ensemble des grandes métropoles marocaines (Casablanca, Rabat-Salé, Marrakech, Fès, Tanger, Agadir, etc.) en liaison directe avec nos officines partenaires.\n"
                "• **Délais de livraison :** Livraison express en 2 à 4 heures dans les zones urbaines, ou dans la journée selon l'heure de validation de votre commande.\n"
                "• **Mode de règlement :** Paiement sécurisé à la livraison (espèces en dirhams marocains - MAD) après vérification de votre colis."
            )

    # 7. HORAIRES / أوقات العمل
    hours_keywords = [
        'horaire', 'horaires', 'heure', 'heures', 'ouverture', 'fermeture', 'quand',
        'أوقات', 'ساعات', 'مواعيد', 'فتح', 'إغلاق', 'أوقات العمل',
        'wa9t', 'wa9tach', 'waqtach', 'imta', 'fawqach', 'khedma', 'katsdo', 'kat7llo'
    ]
    if any(k in query_lower for k in hours_keywords):
        if lang == 'darija_ar':
            return (
                "⏰ **أوقات عمل الصيدليات فالمغرب :**\n"
                "• **التوقيت العادي :** الصيدليات كتحل من الاثنين حتى الجمعة من 08:30/09:00 صباحاً حتى 12:30/13:00 زوالاً، ومن 15:30/16:00 حتى 20:00/20:30 مساءً (أو توقيت مستمر فالمراكز التجارية والمدن الكبرى).\n"
                "• **يوم السبت :** كتحل الصباح، وبعض الصيدليات كتخدم العشية كاملة.\n"
                "• **الليل وأيام العطل :** صيدليات الحراسة كتضمن الخدمة 24/7 دون انقطاع. ويمكنك تتبع الصيدليات المفتوحة الآن عبر خريطتنا التفاعلية."
            )
        elif lang == 'darija_latin':
            return (
                "⏰ **Les horaires d l'khedma d les pharmacies :**\n"
                "• **Tawqit l'3adi :** Men l'itnin tal l'joumou3a men 8h30/9h00 tal 12h30/13h00, w men 15h30/16h00 tal 20h00/20h30 (awla journée continue f ba3d l'quartiers).\n"
                "• **Samedi :** Maftouhin f sba7 w ba3d l'marat tal l'3chiya.\n"
                "• **Lil w l'week-end :** Les pharmacies de garde kaykouno khadamin 24/7. Tqdr tchouf l'carte interactive f l'site bach tchouf li maftouha daba."
            )
        elif lang == 'ar':
            return (
                "⏰ **أوقات عمل الصيدليات بالمملكة المغربية :**\n"
                "• **ساعات العمل المعتادة :** تفتح الصيدليات من الإثنين إلى الجمعة من 08:30/09:00 صباحاً إلى 12:30/13:00 ظهراً، ومن 15:30/16:00 بعد الظهر إلى 20:00/20:30 مساءً (أو بنظام التوقيت المستمر في بعض المناطق الحضرية).\n"
                "• **عطلة نهاية الأسبوع والليل :** تواصل صيدليات الحراسة المداومة على مدار الساعة (24/7) لتلبية كافة الاحتياجات الدوائية العاجلة."
            )
        elif lang == 'en':
            return (
                "⏰ **Standard Pharmacy Working Hours in Morocco:**\n"
                "• **Weekdays:** Monday to Friday, typically 8:30/9:00 AM to 12:30/1:00 PM and 3:30/4:00 PM to 8:00/8:30 PM (continuous daytime hours in select commercial zones).\n"
                "• **Nights & Weekends:** On-call pharmacies (pharmacies de garde) ensure uninterrupted 24/7 service throughout all cities."
            )
        else:
            return (
                "⏰ **Horaires d'ouverture des pharmacies au Maroc :**\n"
                "• **Horaires habituels :** Du lundi au vendredi, généralement de 08h30/09h00 à 12h30/13h00 et de 15h30/16h00 à 20h00/20h30 (ou en journée continue selon les zones urbaines).\n"
                "• **Nuits et jours fériés :** Les pharmacies de garde prennent le relais pour garantir un accès aux soins 24h/24 et 7j/7. Consultez notre carte interactive pour repérer l'officine de garde la plus proche."
            )

    # 8. SUIVI DE COMMANDE / ORDER TRACKING (General explanation)
    tracking_keywords = [
        'suivi', 'suivre', 'statut', 'reference', 'où en est', 'commande',
        'تتبع', 'طلب', 'طلبيتي', 'أين وصل', 'حالة الطلب',
        'ntebba3', 'ntaba3', 'fin wslat', 'fin wsslat', 'status'
    ]
    if any(k in query_lower for k in tracking_keywords):
        if lang == 'darija_ar':
            return (
                "📦 **كيفاش تتبع طلبيتك فـ PharmaCare :**\n"
                "1. دخل لصفحة **[تتبع الطلب](/suivi/)** فالموقع.\n"
                "2. دخل رقم مرجع الطلب ديالك (بحال `CMD-XXXXXX`) ورقم الهاتف اللي درتي فالطلب.\n"
                "3. غادي تشوف مباشرة واش الطلبية فطور المراجعة، تم التواصل مع الصيدلية، في طريق التوصيل، أو تم التسليم.\n\n"
                "💡 يلا عندك رقم الطلب دابا، اكتبو ليا وغادي نشوف ليك الحالة ديالو فوراً !"
            )
        elif lang == 'darija_latin':
            return (
                "📦 **Kifach ttebba3 la commande dyalk :**\n"
                "1. Dkhol l page **[Suivre ma commande](/suivi/)**.\n"
                "2. Kteb la référence d la commande dyalk (b7al `CMD-XXXXXX`) w nemra d téléphone li derti f la commande.\n"
                "3. Ghadi ytl3 lik direct l'état : En cours de validation, En préparation, En livraison, awla Livrée.\n\n"
                "💡 Ila 3ndk la référence d la commande daba, ktebha lia hna w ngoul lik fin wslat !"
            )
        elif lang == 'ar':
            return (
                "📦 **تتبع طلبك عبر منصة PharmaCare :**\n"
                "1. توجه إلى صفحة **[تتبع طلبيتي](/suivi/)** عبر القائمة العلوية.\n"
                "2. أدخل المرجع الخاص بطلبك (مثال: `CMD-XXXXXX`) ورقم هاتفك المسجل أثناء الشراء.\n"
                "3. ستظهر لك مراحل معالجة الطلب في الوقت الفعلي (جديدة، تم التواصل مع الصيدلية، قيد التجهيز، قيد التوصيل، مكتملة).\n\n"
                "💡 يمكنك أيضاً كتابة رمز الطلب مباشرة هنا وسأتحقق من حالته فوراً !"
            )
        elif lang == 'en':
            return (
                "📦 **How to Track Your PharmaCare Order:**\n"
                "1. Visit the **[Track Order page](/suivi/)**.\n"
                "2. Enter your order reference code (e.g., `CMD-XXXXXX`) along with your registered phone number.\n"
                "3. You will immediately view live progress: Received, Contacted, In Transit, or Delivered.\n\n"
                "💡 You can also type your `CMD-XXXXXX` reference directly into this chat for an instant status check!"
            )
        else:
            return (
                "📦 **Suivre votre commande sur PharmaCare :**\n"
                "1. Rendez-vous sur la page dédiée **[Suivi de commande](/suivi/)**.\n"
                "2. Saisissez votre référence de commande (ex : `CMD-XXXXXX`) et le numéro de téléphone associé.\n"
                "3. Vous accédez instantanément à l'étape en cours : Nouvelle, Contactée par l'officine, En cours de livraison ou Livrée.\n\n"
                "💡 Vous pouvez également taper votre référence `CMD-XXXXXX` directement dans cette conversation pour une vérification immédiate !"
            )

    # 9. PRODUITS DU CATALOGUE & RECHERCHE SPÉCIFIQUE
    catalogue_keywords = [
        'produit', 'produits', 'catalogue', 'médicament', 'médicaments', 'disponible', 'disponibles',
        'prix', 'tarif', 'combien', 'acheter', 'creme', 'solaire', 'ecran', 'pansement',
        'thermomètre', 'masque', 'serum', 'savon', 'hygiene', 'hygiène', 'bebe', 'bébé', 'dentifrice',
        'منتج', 'منتجات', 'كتالوج', 'أدوية', 'دواء', 'سعر', 'ثمن', 'شراء', 'كمامة', 'معقم', 'مرطب', 'نظافة', 'أطفال',
        'chhal taman', 'chhal dayr', 'kayn dwa', 'adwiya', 'bghit nchri', 'chafcha', 'lingette'
    ]
    if any(k in query_lower for k in catalogue_keywords):
        products = search_catalogue_products(query)
        return build_catalogue_response(products, lang)

    # 10. GREETINGS & INTRODUCTIONS
    greeting_keywords = [
        'bonjour', 'bonsoir', 'salut', 'coucou', 'hello', 'hi', 'aide',
        'salam', 'salamo3alaykom', 'labas', 'kif dayr', 'kidayr',
        'السلام', 'مرحبا', 'أهلا', 'صباح الخير', 'مساء الخير', 'سلام'
    ]
    if any(k in query_lower for k in greeting_keywords) and len(query.split()) <= 4:
        if lang == 'darija_ar':
            return (
                "👋 **مرحباً بك فـ PharmaCare المغرب !**\n"
                "أنا المساعد الذكي الخاص بك. نقدر نعاونك فـ :\n"
                "• 📍 تحديد صيدليات الحراسة المفتوحة دابا\n"
                "• 💊 معلومات حول الأدوية المتاحة (دوليبران، منتجات النظافة، العناية بالبشرة والأطفال)\n"
                "• 📋 الإرشادات الخاصة بالوصفات الطبية (الروشيطة)\n"
                "• 🚚 تفاصيل التوصيل حتى لباب الدار ومتابعة الطلبيات\n"
                "• 🚨 أرقام المستعجلات فالمغرب (141 / 15)\n\n"
                "بشنو نقدر نعاونك اليوم ؟"
            )
        elif lang == 'darija_latin':
            return (
                "👋 **Marhaba bik f PharmaCare Maroc !**\n"
                "Ana l'assistant intelligent dyalk. Nqdr n3awnk f :\n"
                "• 📍 Les pharmacies de garde li maftouhin daba qrab lik\n"
                "• 💊 L'produits w les médicaments li kaynin f l'catalogue\n"
                "• 📋 Ma3loumat 3la l'ordonnances w l'khlas\n"
                "• 🚚 La livraison tal dar w suivi d la commande\n"
                "• 🚨 Numérowat d l'urgence f l'Maghrib (141 / 15)\n\n"
                "Bchou نقدر n3awnk lyoum ?"
            )
        elif lang == 'ar':
            return (
                "👋 **أهلاً وسهلاً بك في PharmaCare المغرب !**\n"
                "أنا مساعدك الصيدلي الرقمي الذكي. يسعدني مساعدتك في :\n"
                "• 📍 معرفة صيدليات الحراسة المفتوحة حالياً بالقرب منك\n"
                "• 💊 استعراض الأدوية ومنتجات العناية والبارافارماسي وأسعارها بالدرهم\n"
                "• 📋 ضوابط صرف الوصفات الطبية المعتمدة\n"
                "• 🚚 شروط التوصيل للمنازل وتتبع حالة الطلبات\n"
                "• 🚨 أرقام الطوارئ والإسعاف الطبي في المملكة (141 و 15)\n\n"
                "كيف يمكنني خدمتك اليوم ؟"
            )
        elif lang == 'en':
            return (
                "👋 **Welcome to PharmaCare Morocco!**\n"
                "I am your digital pharmacy assistant. I can assist you with:\n"
                "• 📍 Finding open and on-call pharmacies nearby\n"
                "• 💊 Looking up available products, healthcare items & prices in MAD\n"
                "• 📋 Prescription guidelines and delivery services\n"
                "• 📦 Real-time order tracking (`CMD-XXXXXX`)\n"
                "• 🚨 Moroccan emergency hotlines (141 / 15)\n\n"
                "How may I assist you today?"
            )
        else:
            return (
                "👋 **Bienvenue sur PharmaCare Maroc !**\n"
                "Je suis votre assistant pharmaceutique digital. Je suis là pour vous accompagner sur :\n"
                "• 📍 La localisation des **pharmacies de garde** ouvertes en ce moment\n"
                "• 💊 Les **produits du catalogue** (prix en MAD, parapharmacie, premiers soins)\n"
                "• 📋 Les règles relatives aux **ordonnances médicales**\n"
                "• 🚚 La **livraison rapide à domicile** et le **suivi de votre commande**\n"
                "• 🚨 Les **numéros d'urgence marocains** (SAMU 141, Protection Civile 15)\n\n"
                "Comment puis-je vous aider aujourd'hui ?"
            )

    # 11. DEFAULT INTELLIGENT HELPFUL FALLBACK
    # Check if any products match
    sample_products = search_catalogue_products(query, limit=3)
    products_extra = ""
    if sample_products:
        products_extra = "\n\n" + build_catalogue_response(sample_products, lang)

    if lang in ('darija_ar', 'ar'):
        return (
            "شكراً على رسالتك. بصفتي المساعد الذكي لـ PharmaCare بالمغرب، يسعدني دائماً تقديم المساعدة في كل ما يتعلق بالصحة والخدمات الصيدلانية :\n\n"
            "• 📍 **صيدليات الحراسة :** يمكنك الاطلاع على الصيدليات المداومة عبر خريطتنا التفاعلية.\n"
            "• 💊 **الأدوية والكتالوج :** اسألني عن أي منتج أو دواء لمعرفة تفاصيله وثمنه بالدرهم.\n"
            "• 🚚 **التوصيل والطلبات :** نوفر التوصيل السريع إلى المنزل مع الدفع عند الاستلام.\n"
            "• 📦 **تتبع الطلبيات :** أدخل رمز طلبك لمتابعة حالته مباشرة.\n"
            "• 🚨 **المستعجلات :** اتصل بالرقم 141 للإسعاف الطبي أو 15 للوقاية المدنية.\n\n"
            "⚠️ *لأي استشارة علاجية شخصية، نوصي دائماً بالتواصل مع طبيبك المعالج أو الصيدلي المعتمد.*"
            + products_extra
        )
    elif lang == 'darija_latin':
        return (
            "Chokran 3la l'message dyalk. B sifat diali assistant d PharmaCare f l'Maghrib, ana hna bach n3awnk f :\n\n"
            "• 📍 **Les pharmacies de garde :** Tqdr tchouf li maftouhin f l'carte interactive.\n"
            "• 💊 **L'adwiya w l'catalogue :** Sewelni 3la ay dwa awla produit parapharmaceutique w taman dyalo b DH.\n"
            "• 🚚 **La livraison :** Tawsil tal dar w l'khlas 3nd l'istilam (cash).\n"
            "• 📦 **Suivi commande :** Kteb la référence d la commande dyalk bach tchouf fin wslat.\n"
            "• 🚨 **Les urgences :** 3ayet l 141 (SAMU) awla 15 (Protection Civile).\n\n"
            "⚠️ *Pour les questions médicales spécifiques, sewel l'pharmacien awla tbib dyalk.*"
            + products_extra
        )
    elif lang == 'en':
        return (
            "Thank you for contacting PharmaCare Morocco. As your digital pharmacy assistant, I am at your service for:\n\n"
            "• 📍 **On-Call Pharmacies:** Locate 24/7 duty pharmacies on our interactive map.\n"
            "• 💊 **Medications & Catalogue:** Ask about any health product or check listed prices in MAD.\n"
            "• 🚚 **Home Delivery:** Fast delivery across Morocco with Cash on Delivery.\n"
            "• 📦 **Order Tracking:** Check the status of your order using your reference number.\n"
            "• 🚨 **Emergency Hotlines:** Moroccan medical emergency services: SAMU 141 / Ambulance 15.\n\n"
            "⚠️ *For personalized medical diagnoses and treatment plans, please consult a licensed doctor or pharmacist.*"
            + products_extra
        )
    else:
        return (
            "Merci pour votre message. En tant qu'assistant digital PharmaCare Maroc, je suis à votre disposition pour vous orienter :\n\n"
            "• 📍 **Pharmacies de garde :** Consultez les officines ouvertes jour et nuit via notre carte interactive.\n"
            "• 💊 **Médicaments & Catalogue :** Renseignez-vous sur nos articles disponibles et leurs prix en dirhams (MAD).\n"
            "• 📋 **Ordonnances :** Conseils pour commander vos prescriptions en toute sécurité.\n"
            "• 🚚 **Livraison & Suivi :** Expédition rapide à domicile et paiement à la livraison.\n"
            "• 🚨 **Urgences médicales au Maroc :** SAMU (141) et Protection Civile (15).\n\n"
            "⚠️ *Pour tout diagnostic ou conseil médical personnalisé, consultez toujours votre médecin traitant ou votre pharmacien d'officine.*"
            + products_extra
        )
