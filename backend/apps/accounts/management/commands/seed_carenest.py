"""Idempotent development seed command for CareNest (Phase 3 - Task 4).

Usage:
    python manage.py seed_carenest

NOTE: Uses local development demo passwords only. Never run with default
credentials in production.
"""
from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Avg, Count
from django.utils import timezone

from apps.accounts.models import CaregiverProfile, ParentProfile, User
from apps.bookings.models import Booking, ChildRequirement
from apps.caregivers.models import (
    CaregiverAvailabilitySlot,
    CaregiverExperience,
    CaregiverLanguage,
    CaregiverSkill,
)
from apps.chatbot.models import ChatbotIntent
from apps.reviews.models import Review

DEV_PASSWORD = "password123"


class Command(BaseCommand):
    help = "Seed local SQLite database with realistic CareNest demo records (idempotent)."

    @transaction.atomic
    def handle(self, *args, **options):
        # 1. Admin account
        admin_user, created = User.objects.get_or_create(
            email="admin@carenest.org",
            defaults={
                "first_name": "Rajesh",
                "last_name": "Deshmukh",
                "phone": "+91 98200 10001",
                "role": User.Role.ADMIN,
                "city": "Mumbai",
                "state": "MH",
                "postal_code": "400054",
                "is_staff": True,
                "is_superuser": True,
                "is_email_verified": True,
            },
        )
        if created:
            admin_user.set_password(DEV_PASSWORD)
            admin_user.save()

        # 2. Parent accounts & child requirements
        priya, created = User.objects.get_or_create(
            email="parent@carenest.org",
            defaults={
                "first_name": "Priya",
                "last_name": "Sharma",
                "phone": "+91 98201 43287",
                "role": User.Role.PARENT,
                "street_address": "Flat 402, Shanti Residency, Bandra West",
                "apt_unit": "Flat 402",
                "city": "Mumbai",
                "state": "MH",
                "postal_code": "400050",
                "emergency_contact_name": "Rahul Sharma",
                "emergency_contact_relationship": "Spouse / Co-Parent",
                "emergency_contact_phone": "+91 98203 98765",
                "is_email_verified": True,
                "is_phone_verified": True,
            },
        )
        if created:
            priya.set_password(DEV_PASSWORD)
            priya.save()
        priya_profile, _ = ParentProfile.objects.get_or_create(
            user=priya,
            defaults={
                "num_children": "1 Child",
                "primary_child_age": "Toddler (1 - 3 Years)",
                "special_needs": "Nut & food allergy; Allergy kit & inhaler in kitchen.",
                "is_id_verified": True,
            },
        )
        aarav_req, _ = ChildRequirement.objects.get_or_create(
            parent=priya_profile,
            child_name="Aarav",
            defaults={
                "age_category": "Toddler (1 - 3 Years)",
                "health_conditions": ["Nut / Food Allergies"],
                "special_instructions": "Severe nut & dust allergy. Allergy kit & inhaler kept in kitchen cabinet.",
                "required_certifications": ["Pediatric CPR & First Aid", "Early Childhood Education"],
                "language_preference": "English",
                "creative_play": True,
                "typical_schedule": "Part-Time (Morning slots, 3-4 days/week)",
                "max_hourly_rate": Decimal("350.00"),
            },
        )

        rohan, created = User.objects.get_or_create(
            email="rohan.deshmukh@example.com",
            defaults={
                "first_name": "Rohan",
                "last_name": "Deshmukh",
                "phone": "+91 98202 98712",
                "role": User.Role.PARENT,
                "street_address": "14 Link Road, Andheri West",
                "city": "Mumbai",
                "state": "MH",
                "postal_code": "400053",
                "is_email_verified": True,
            },
        )
        if created:
            rohan.set_password(DEV_PASSWORD)
            rohan.save()
        rohan_profile, _ = ParentProfile.objects.get_or_create(
            user=rohan,
            defaults={
                "num_children": "1 Child",
                "primary_child_age": "Infant (0 - 12 Months)",
                "is_id_verified": True,
            },
        )
        ananya_req, _ = ChildRequirement.objects.get_or_create(
            parent=rohan_profile,
            child_name="Ananya",
            defaults={
                "age_category": "Infant (0 - 12 Months)",
                "health_conditions": [],
                "special_instructions": "Bottle feeding at 2:00 PM & 4:30 PM. Tummy time routine.",
                "required_certifications": ["Pediatric CPR & First Aid"],
                "language_preference": "English & Hindi (Bilingual)",
                "creative_play": False,
                "typical_schedule": "Part-Time (Morning slots, 3-4 days/week)",
                "max_hourly_rate": Decimal("350.00"),
            },
        )

        # 3. Caregiver accounts & rich profiles
        caregivers_data = [
            {
                "email": "caregiver@carenest.org",
                "first_name": "Neha",
                "last_name": "Verma",
                "phone": "+91 98204 23456",
                "street_address": "22 SV Road, Santacruz West",
                "apt_unit": "Flat 301",
                "city": "Mumbai",
                "state": "MH",
                "postal_code": "400054",
                "headline": "Certified Early Childhood Educator with 6+ years infant and toddler care experience",
                "bio": "Passionate educator specializing in infant milestones, allergy safety, and Montessori sensory play.",
                "years_experience": "5 - 10 Years",
                "hourly_rate": Decimal("250.00"),
                "weekend_surcharge": Decimal("30.00"),
                "extra_sibling_rate": Decimal("50.00"),
                "travel_radius_miles": 8,
                "has_vehicle": True,
                "clean_driving_record": True,
                "neighborhoods": ["Bandra West", "Andheri West", "Juhu", "Marina"],
                "tier": CaregiverProfile.VerificationTier.TIER_3,
                "status": CaregiverProfile.VerificationStatus.APPROVED,
                "skills": [
                    ("Medical & Emergency Safety", "Pediatric CPR & First Aid", "Certified Expert", "Indian Red Cross Society", True),
                    ("Medical & Emergency Safety", "Food Allergy & Inhaler First Aid", "Advanced", "Indian Pediatric Safety Council", True),
                    ("Developmental & Care", "Infant Care (0-12m)", "Certified Expert", "", False),
                    ("Developmental & Care", "Toddler Potty Training", "Advanced", "", False),
                    ("Educational & Tutoring", "Montessori Early Learning", "Certified Expert", "", True),
                ],
                "languages": [("English", "Native / Bilingual"), ("Hindi", "Conversational"), ("Indian Sign Language", "Basic")],
                "experiences": [
                    ("Private Full-Time Nanny", "The Kulkarni Family", "2023-01", "", True, "Infants & Toddlers (0-3 yrs)", "Primary caregiver managing daily routines, allergy-safe meals, and sensory play."),
                    ("Lead Toddler Educator", "Little Millennium Preschool", "2021-08", "2022-12", False, "Toddlers (1.5-3 yrs)", "Led classroom of 8 toddlers with Montessori curriculum and on-site First Aid."),
                ],
            },
            {
                "email": "meera.iyer@example.com",
                "first_name": "Meera",
                "last_name": "Iyer",
                "phone": "+91 98205 34567",
                "street_address": "45 LBS Marg, Ghatkopar West",
                "apt_unit": "",
                "city": "Mumbai",
                "state": "MH",
                "postal_code": "400086",
                "headline": "Bilingual Special Needs & Autism Support Specialist",
                "bio": "Dedicated caregiver fluent in English and Hindi with experience supporting neurodivergent children.",
                "years_experience": "5 - 10 Years",
                "hourly_rate": Decimal("300.00"),
                "weekend_surcharge": Decimal("20.00"),
                "extra_sibling_rate": Decimal("50.00"),
                "travel_radius_miles": 12,
                "has_vehicle": True,
                "clean_driving_record": True,
                "neighborhoods": ["Andheri West", "Juhu", "Bandra West"],
                "tier": CaregiverProfile.VerificationTier.TIER_3,
                "status": CaregiverProfile.VerificationStatus.APPROVED,
                "skills": [
                    ("Special Needs Support", "Autism Spectrum & Sensory Needs", "Certified Expert", "National Care Board of India", True),
                    ("Medical & Emergency Safety", "Pediatric CPR & First Aid", "Certified Expert", "IAP", True),
                    ("Developmental & Care", "Infant Care (0-12m)", "Advanced", "", False),
                ],
                "languages": [("English", "Fluent"), ("Hindi", "Native / Bilingual")],
                "experiences": [
                    ("Special Needs Behavioral Aide", "Mumbai MMR Kids Therapy", "2020-05", "", True, "Toddlers & School Age", "1-on-1 sensory integration and speech support sessions."),
                ],
            },
            {
                "email": "arjun.mehta@example.com",
                "first_name": "Arjun",
                "last_name": "Mehta",
                "phone": "+91 98206 45678",
                "street_address": "18 Linking Road, Khar West",
                "apt_unit": "",
                "city": "Mumbai",
                "state": "MH",
                "postal_code": "400052",
                "headline": "Pediatric Care Aide & Elementary Homework Tutor",
                "bio": "Patient, energetic caregiver combining pediatric first aid readiness with creative STEM tutoring.",
                "years_experience": "3 - 5 Years",
                "hourly_rate": Decimal("280.00"),
                "weekend_surcharge": Decimal("0.00"),
                "extra_sibling_rate": Decimal("40.00"),
                "travel_radius_miles": 10,
                "has_vehicle": False,
                "clean_driving_record": True,
                "neighborhoods": ["Bandra West", "Marina", "Dadar West"],
                "tier": CaregiverProfile.VerificationTier.TIER_3,
                "status": CaregiverProfile.VerificationStatus.APPROVED,
                "skills": [
                    ("Medical & Emergency Safety", "Pediatric CPR & First Aid", "Certified Expert", "Indian Red Cross Society", True),
                    ("Educational & Tutoring", "Homework & Math Tutoring", "Advanced", "", False),
                    ("Developmental & Care", "Arts, Crafts & Outdoor Activities", "Experienced", "", False),
                ],
                "languages": [("English", "Native / Bilingual"), ("Tamil", "Fluent")],
                "experiences": [
                    ("After-School Mentor & Tutor", "Bandra Bal Vikas Kendra", "2022-09", "", True, "School Age (6-12 yrs)", "Supervised homework, outdoor play, and reading enrichment."),
                ],
            },
            {
                "email": "kavya.nair@example.com",
                "first_name": "Kavya",
                "last_name": "Nair",
                "phone": "+91 98207 56789",
                "street_address": "78 JP Road, Versova",
                "apt_unit": "",
                "city": "Mumbai",
                "state": "MH",
                "postal_code": "400061",
                "headline": "Newborn Care Specialist (Pending Verification)",
                "bio": "New to CareNest with 4 years of newborn overnight and sleep-training experience.",
                "years_experience": "3 - 5 Years",
                "hourly_rate": Decimal("260.00"),
                "weekend_surcharge": Decimal("20.00"),
                "extra_sibling_rate": Decimal("50.00"),
                "travel_radius_miles": 6,
                "has_vehicle": True,
                "clean_driving_record": True,
                "neighborhoods": ["Bandra West", "Juhu"],
                "tier": CaregiverProfile.VerificationTier.UNVERIFIED,
                "status": CaregiverProfile.VerificationStatus.PENDING,
                "skills": [
                    ("Developmental & Care", "Newborn Sleep Training", "Advanced", "", False),
                ],
                "languages": [("English", "Native / Bilingual")],
                "experiences": [],
            },
        ]

        cg_profiles = {}
        for item in caregivers_data:
            cg_user, created = User.objects.get_or_create(
                email=item["email"],
                defaults={
                    "first_name": item["first_name"],
                    "last_name": item["last_name"],
                    "phone": item["phone"],
                    "role": User.Role.CAREGIVER,
                    "street_address": item["street_address"],
                    "apt_unit": item["apt_unit"],
                    "city": item["city"],
                    "state": item["state"],
                    "postal_code": item["postal_code"],
                    "is_email_verified": True,
                },
            )
            if created:
                cg_user.set_password(DEV_PASSWORD)
                cg_user.save()

            profile, _ = CaregiverProfile.objects.update_or_create(
                user=cg_user,
                defaults={
                    "headline": item["headline"],
                    "bio": item["bio"],
                    "years_experience": item["years_experience"],
                    "hourly_rate": item["hourly_rate"],
                    "weekend_surcharge": item["weekend_surcharge"],
                    "extra_sibling_rate": item["extra_sibling_rate"],
                    "travel_radius_miles": item["travel_radius_miles"],
                    "has_vehicle": item["has_vehicle"],
                    "clean_driving_record": item["clean_driving_record"],
                    "neighborhoods": item["neighborhoods"],
                    "verification_tier": item["tier"],
                    "verification_status": item["status"],
                    "is_visible_in_search": item["status"] == CaregiverProfile.VerificationStatus.APPROVED,
                },
            )
            cg_profiles[item["email"]] = profile

            for cat, name, prof, body, verified in item["skills"]:
                CaregiverSkill.objects.get_or_create(
                    caregiver=profile,
                    name=name,
                    defaults={
                        "category": cat,
                        "proficiency": prof,
                        "issuing_body": body,
                        "is_verified": verified,
                    },
                )
            for lang, prof in item["languages"]:
                CaregiverLanguage.objects.get_or_create(
                    caregiver=profile,
                    language=lang,
                    defaults={"proficiency": prof, "can_teach_children": True},
                )
            for title, emp, start, end, current, ages, desc in item["experiences"]:
                CaregiverExperience.objects.get_or_create(
                    caregiver=profile,
                    job_title=title,
                    employer_name=emp,
                    defaults={
                        "start_month": start,
                        "end_month": end,
                        "is_current": current,
                        "age_groups": ages,
                        "description": desc,
                        "is_reference_verified": True,
                    },
                )
            for day in ("mon", "tue", "wed", "thu", "fri"):
                for slot in ("morning", "afternoon"):
                    CaregiverAvailabilitySlot.objects.get_or_create(
                        caregiver=profile,
                        day=day,
                        slot=slot,
                        defaults={"is_open": True},
                    )

        neha_profile = cg_profiles["caregiver@carenest.org"]
        meera_profile = cg_profiles["meera.iyer@example.com"]
        arjun_profile = cg_profiles["arjun.mehta@example.com"]

        # 4. Sample bookings
        b_completed, _ = Booking.objects.get_or_create(
            booking_ref="CN-7711",
            defaults={
                "parent": priya,
                "caregiver": neha_profile,
                "child_requirement": aarav_req,
                "child_name": "Aarav",
                "session_date": date(2026, 7, 14),
                "start_time": "9:00 AM",
                "duration_hours": 4,
                "hourly_rate": Decimal("250.00"),
                "subtotal": Decimal("1000.00"),
                "guarantee_fee": Decimal("0.00"),
                "total_amount": Decimal("1000.00"),
                "location": "Flat 402, Shanti Residency, Bandra West, Mumbai, Maharashtra",
                "instructions": "Nut & food allergy. Allergy kit & inhaler in kitchen.",
                "emergency_phone": "+91 98201 43287",
                "status": Booking.Status.COMPLETED,
                "escrow_status": Booking.EscrowStatus.PAYOUT_DEPOSITED,
            },
        )
        Booking.objects.get_or_create(
            booking_ref="CN-9042",
            defaults={
                "parent": priya,
                "caregiver": neha_profile,
                "child_requirement": aarav_req,
                "child_name": "Aarav",
                "session_date": date(2026, 9, 1),
                "start_time": "9:00 AM",
                "duration_hours": 4,
                "hourly_rate": Decimal("250.00"),
                "subtotal": Decimal("1000.00"),
                "guarantee_fee": Decimal("0.00"),
                "total_amount": Decimal("1000.00"),
                "location": "Flat 402, Shanti Residency, Bandra West, Mumbai, Maharashtra",
                "instructions": "Nut & food allergy. Lunch at 11:30 AM, afternoon nap.",
                "emergency_phone": "+91 98201 43287",
                "status": Booking.Status.CONFIRMED,
                "escrow_status": Booking.EscrowStatus.ESCROW_HELD,
            },
        )
        Booking.objects.get_or_create(
            booking_ref="CN-9043",
            defaults={
                "parent": rohan,
                "caregiver": arjun_profile,
                "child_requirement": ananya_req,
                "child_name": "Ananya",
                "session_date": date(2026, 9, 4),
                "start_time": "1:00 PM",
                "duration_hours": 4,
                "hourly_rate": Decimal("280.00"),
                "subtotal": Decimal("1120.00"),
                "guarantee_fee": Decimal("0.00"),
                "total_amount": Decimal("1120.00"),
                "location": "14 Link Road, Andheri West, Mumbai, Maharashtra",
                "instructions": "Bottle feeding at 2:00 PM & 4:30 PM.",
                "emergency_phone": "+91 98202 98712",
                "status": Booking.Status.PENDING,
                "escrow_status": Booking.EscrowStatus.HELD_PENDING_ACCEPT,
            },
        )

        # 5. Reviews (genuine + 1 flagged example)
        Review.objects.get_or_create(
            booking=b_completed,
            defaults={
                "author": priya,
                "caregiver": neha_profile,
                "rating": 5,
                "punctuality_rating": 5,
                "safety_rating": 5,
                "allergy_protocol_rating": 5,
                "communication_rating": 5,
                "headline": "Exceptional care and allergy attention!",
                "comment": "Neha was punctual, warm with our toddler Aarav, and followed his nut & food allergy precautions meticulously.",
                "caregiver_reply": "Thank you Priya! Aarav was an absolute joy to care for.",
                "replied_at": timezone.now(),
                "is_public": True,
                "is_suspicious": False,
                "moderation_status": Review.ModerationStatus.PUBLISHED,
            },
        )
        Review.objects.get_or_create(
            author=rohan,
            caregiver=meera_profile,
            headline="Calm, bilingual, and super attentive",
            defaults={
                "rating": 5,
                "punctuality_rating": 5,
                "safety_rating": 5,
                "communication_rating": 5,
                "comment": "Meera engaged Ananya with gentle Hindi nursery rhymes and kept us updated all afternoon.",
                "is_public": True,
                "is_suspicious": False,
                "moderation_status": Review.ModerationStatus.PUBLISHED,
            },
        )
        Review.objects.get_or_create(
            author=priya,
            caregiver=arjun_profile,
            headline="Creative, patient, and reliable",
            defaults={
                "rating": 5,
                "punctuality_rating": 5,
                "safety_rating": 5,
                "communication_rating": 4,
                "comment": "Arjun engaged Aarav with creative arts and was very gentle and patient. Will definitely book again!",
                "is_public": True,
                "is_suspicious": False,
                "moderation_status": Review.ModerationStatus.PUBLISHED,
            },
        )
        Review.objects.get_or_create(
            author=rohan,
            caregiver=meera_profile,
            headline="Spam sample review",
            defaults={
                "rating": 5,
                "punctuality_rating": 5,
                "safety_rating": 5,
                "comment": "best best good best service fast book now best great super best",
                "is_public": False,
                "is_suspicious": True,
                "nlp_flags": ["repetitive_keyword_burst", "unverified_booking"],
                "moderation_status": Review.ModerationStatus.FLAGGED,
            },
        )

        # Recompute cached caregiver rating aggregates from published non-suspicious reviews
        for profile in cg_profiles.values():
            agg = Review.objects.filter(
                caregiver=profile,
                is_public=True,
                is_suspicious=False,
                moderation_status=Review.ModerationStatus.PUBLISHED,
            ).aggregate(avg=Avg("rating"), cnt=Count("id"))
            profile.average_rating = Decimal(str(round(agg["avg"] or 0.0, 2)))
            profile.review_count = agg["cnt"] or 0
            profile.save(update_fields=["average_rating", "review_count"])

        # 6. Chatbot knowledge base intents
        intents = [
            (
                "verification_rules",
                "Safety & Verification",
                [
                    "How do background checks work?",
                    "How does CareNest verify caregiver criminal backgrounds?",
                    "Are caregivers verified?",
                    "What verification documents are checked?",
                    "How do you screen nannies and babysitters?",
                ],
                "All CareNest caregivers undergo mandatory government photo ID checks, nationwide criminal background screening, and pediatric CPR/first aid validation before receiving a Verified badge.",
            ),
            (
                "cancel_refund_policy",
                "Bookings & Payments",
                [
                    "What is the cancellation policy?",
                    "Can I get a refund if I cancel?",
                    "How do escrow payments work?",
                    "When am I charged for a booking?",
                ],
                "Payments are held securely until your session completes satisfactorily. Free cancellation and full refunds are available up to 12 hours before the session start time.",
            ),
            (
                "hybrid_matching_explained",
                "AI Algorithms",
                [
                    "How does AI recommendation matching work?",
                    "What is the match score?",
                    "How are caregivers ranked for my child?",
                ],
                "CareNest combines content-based matching (skills, allergies, languages, distance, budget, availability) with collaborative filtering based on verified parent ratings to rank the best caregivers for your child.",
            ),
            (
                "parent_prep_checklist",
                "Childcare & First Aid Advice",
                [
                    "How should I prepare for my first babysitter?",
                    "What checklist should I leave for a caregiver?",
                    "First time booking tips",
                ],
                "Leave written emergency contacts, allergy/medication instructions (like inhaler & allergy kit location), feeding and nap schedules, house rules, and a quick tour of exits and first aid supplies.",
            ),
            (
                "allergy_safety",
                "Childcare & First Aid Advice",
                [
                    "Can caregivers handle food & dust allergies?",
                    "Are sitters trained in allergy & inhaler care?",
                    "How do I list food allergies?",
                ],
                "Add allergies and medication instructions under Child Requirements. Our matching engine prioritizes caregivers certified in Pediatric CPR, First Aid, and allergy/inhaler protocols.",
            ),
            (
                "booking_how_to",
                "Bookings & Payments",
                [
                    "How do I book a caregiver?",
                    "How do I schedule a session?",
                    "Can I reschedule a booking?",
                ],
                "Open a caregiver profile, select your child, date, start time, and duration, then submit a booking request. You can reschedule or cancel directly from My Bookings.",
            ),
            (
                "fake_review_detection",
                "AI Algorithms",
                [
                    "How does CareNest detect fake reviews?",
                    "How do you stop spam or bot reviews?",
                    "What is the NLP fake review filter?",
                ],
                "Every review is checked by CareNest's NLP classifier (TF-IDF + LogisticRegression) alongside checks for keyword repetition, promotional spam, and rating contradictions. Suspicious reviews are automatically flagged for admin review without affecting caregiver ratings.",
            ),
            (
                "manage_child_profile",
                "Childcare & First Aid Advice",
                [
                    "How do I update special needs for my child?",
                    "How do I edit child requirements?",
                    "Where do I manage child health profiles?",
                ],
                "Go to Parent Portal -> Child Requirements to update your child's age group, food allergies, medication/allergy kit & inhaler instructions, required certifications, language preferences, and hourly budget. AI recommendations update immediately from those settings.",
            ),
        ]
        for code, category, phrases, answer in intents:
            ChatbotIntent.objects.update_or_create(
                intent_code=code,
                defaults={
                    "category": category,
                    "training_phrases": phrases,
                    "response_text": answer,
                    "is_active": True,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"CareNest seed complete: {User.objects.count()} users, "
                f"{CaregiverProfile.objects.count()} caregivers, "
                f"{Booking.objects.count()} bookings, "
                f"{Review.objects.count()} reviews, "
                f"{ChatbotIntent.objects.count()} chatbot intents."
            )
        )
