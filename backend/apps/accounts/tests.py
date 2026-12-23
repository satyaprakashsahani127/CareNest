"""Comprehensive end-to-end integration test suite for CareNest (Phase 6 - Task 1)."""
from datetime import date
from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import CaregiverProfile, ParentProfile, User
from apps.bookings.models import Booking, ChildRequirement
from apps.caregivers.models import CaregiverLanguage, CaregiverSkill, VerificationAuditLog
from apps.chatbot.models import ChatbotIntent, ChatMessageLog
from apps.reviews.models import Review


class CareNestIntegrationTests(TestCase):
    """Covers auth/RBAC, search, bookings, NLP reviews, chatbot, AI matching & admin."""

    def setUp(self):
        self.client = APIClient()

        # Seed minimal isolated test records
        self.admin = User.objects.create_superuser(
            email="admin@test.org",
            password="password123",
            first_name="Rajesh",
            last_name="Admin",
        )
        self.parent = User.objects.create_user(
            email="parent@test.org",
            password="password123",
            first_name="Priya",
            last_name="Sharma",
            role=User.Role.PARENT,
            city="Mumbai",
            state="MH",
        )
        self.parent_profile = ParentProfile.objects.create(
            user=self.parent,
            num_children="1 Child",
            primary_child_age="Toddler (1 - 3 Years)",
        )
        self.child_req = ChildRequirement.objects.create(
            parent=self.parent_profile,
            child_name="Aarav",
            age_category="Toddler (1 - 3 Years)",
            health_conditions=["Peanut / Food Allergies"],
            required_certifications=["Pediatric CPR & First Aid"],
            language_preference="English",
            max_hourly_rate=Decimal("350.00"),
        )

        # Approved Tier 3 caregiver
        self.cg_user = User.objects.create_user(
            email="neha@test.org",
            password="password123",
            first_name="Neha",
            last_name="Verma",
            role=User.Role.CAREGIVER,
            city="Mumbai",
            state="MH",
        )
        self.cg_profile = CaregiverProfile.objects.create(
            user=self.cg_user,
            headline="Certified toddler educator and allergy specialist",
            bio="Experienced with infant and toddler care.",
            hourly_rate=Decimal("250.00"),
            verification_tier=CaregiverProfile.VerificationTier.TIER_3,
            verification_status=CaregiverProfile.VerificationStatus.APPROVED,
            is_visible_in_search=True,
        )
        CaregiverSkill.objects.create(
            caregiver=self.cg_profile,
            category="Medical & Emergency Safety",
            name="Pediatric CPR & First Aid",
            proficiency="Certified Expert",
            is_verified=True,
        )
        CaregiverSkill.objects.create(
            caregiver=self.cg_profile,
            category="Medical & Emergency Safety",
            name="Food Allergy & EpiPen Administration",
            proficiency="Advanced",
            is_verified=True,
        )
        CaregiverLanguage.objects.create(
            caregiver=self.cg_profile,
            language="English",
            proficiency="Native / Bilingual",
        )

        # Pending caregiver (must not appear in public search)
        self.pending_user = User.objects.create_user(
            email="kavya@test.org",
            password="password123",
            first_name="Kavya",
            last_name="Nair",
            role=User.Role.CAREGIVER,
            city="Mumbai",
            state="MH",
        )
        self.pending_profile = CaregiverProfile.objects.create(
            user=self.pending_user,
            headline="Newborn care specialist",
            hourly_rate=Decimal("260.00"),
            verification_tier=CaregiverProfile.VerificationTier.UNVERIFIED,
            verification_status=CaregiverProfile.VerificationStatus.PENDING,
            is_visible_in_search=False,
        )

        # Chatbot intent
        ChatbotIntent.objects.create(
            intent_code="verification_rules",
            category="Safety & Verification",
            training_phrases=["How do background checks work?", "Are caregivers verified?"],
            response_text="All caregivers undergo ID checks, criminal screening, and CPR validation.",
            is_active=True,
        )

    def _auth_header(self, email, role):
        res = self.client.post(
            "/api/accounts/login/",
            {"email": email, "password": "password123", "role": role},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        token = res.json()["data"]["tokens"]["access"]
        return {"HTTP_AUTHORIZATION": f"Bearer {token}"}

    def test_root_and_health_endpoints(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        res = self.client.get("/api/health/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

    def test_register_duplicate_and_admin_block(self):
        bad_admin = self.client.post(
            "/api/accounts/register/",
            {
                "role": "admin",
                "first_name": "Evil",
                "last_name": "User",
                "email": "evil@test.org",
                "phone": "555-0000",
                "city": "SF",
                "postal_code": "400054",
                "password": "password123",
                "confirm_password": "password123",
                "terms_accepted": True,
            },
            format="json",
        )
        self.assertEqual(bad_admin.status_code, 400)

        dup = self.client.post(
            "/api/accounts/register/",
            {
                "role": "parent",
                "first_name": "Priya",
                "last_name": "Dup",
                "email": "parent@test.org",
                "phone": "555-1111",
                "city": "Mumbai",
                "postal_code": "400050",
                "password": "password123",
                "confirm_password": "password123",
                "terms_accepted": True,
            },
            format="json",
        )
        self.assertEqual(dup.status_code, 400)

    def test_login_role_and_password_checks(self):
        wrong_pw = self.client.post(
            "/api/accounts/login/",
            {"email": "parent@test.org", "password": "wrong", "role": "parent"},
            format="json",
        )
        self.assertEqual(wrong_pw.status_code, 401)

        wrong_role = self.client.post(
            "/api/accounts/login/",
            {"email": "parent@test.org", "password": "password123", "role": "admin"},
            format="json",
        )
        self.assertEqual(wrong_role.status_code, 403)

    def test_caregiver_search_tokenized_and_hides_pending(self):
        res = self.client.get("/api/caregivers/search/?q=toddler%20CPR&location=Mumbai")
        self.assertEqual(res.status_code, 200)
        body = res.json()["data"]
        self.assertEqual(body["total"], 1)
        self.assertEqual(body["results"][0]["full_name"], "Neha Verma")

    def test_booking_authoritative_pricing_and_lifecycle_rbac(self):
        parent_hdr = self._auth_header("parent@test.org", "parent")
        cg_hdr = self._auth_header("neha@test.org", "caregiver")

        # Client sends tampered hourly_rate of 150.00; server must charge Neha's DB rate (250.00)
        create = self.client.post(
            "/api/bookings/",
            {
                "caregiver_id": self.cg_profile.pk,
                "child_id": self.child_req.pk,
                "session_date": str(date(2026, 9, 10)),
                "start_time": "9:00 AM",
                "duration_hours": 4,
                "hourly_rate": "150.00",
                "location": "Flat 402, Shanti Residency, Bandra West, Mumbai",
                "emergency_phone": "555-432-8765",
                "policy_accepted": True,
            },
            format="json",
            **parent_hdr,
        )
        self.assertEqual(create.status_code, 201)
        booking = create.json()["data"]["booking"]
        self.assertEqual(booking["pricing"]["hourly_rate"], "250.00")
        self.assertEqual(booking["pricing"]["total"], "1000.00")
        ref = booking["booking_ref"]

        # Parent cannot accept own booking
        parent_accept = self.client.post(f"/api/bookings/{ref}/accept/", {}, format="json", **parent_hdr)
        self.assertEqual(parent_accept.status_code, 403)

        # Caregiver accepts and completes booking
        cg_accept = self.client.post(f"/api/bookings/{ref}/accept/", {}, format="json", **cg_hdr)
        self.assertEqual(cg_accept.status_code, 200)
        self.assertEqual(cg_accept.json()["data"]["booking"]["status"], "confirmed")
        self.assertEqual(cg_accept.json()["data"]["booking"]["escrow_status"], "escrow_held")

        cg_done = self.client.post(f"/api/bookings/{ref}/complete/", {}, format="json", **cg_hdr)
        self.assertEqual(cg_done.status_code, 200)
        self.assertEqual(cg_done.json()["data"]["booking"]["escrow_status"], "payout_deposited")

    def test_review_nlp_auto_flags_spam_without_affecting_rating(self):
        parent_hdr = self._auth_header("parent@test.org", "parent")

        genuine = self.client.post(
            "/api/reviews/",
            {
                "booking_ref": "CN-GEN-1",
                "caregiver_id": self.cg_profile.pk,
                "rating": 5,
                "headline": "Wonderful allergy-safe care",
                "comment": "Neha was punctual, warm with our toddler Aarav, and followed his peanut allergy notes carefully.",
            },
            format="json",
            **parent_hdr,
        )
        self.assertEqual(genuine.status_code, 201)
        self.assertFalse(genuine.json()["data"]["review"]["is_suspicious"])

        spam = self.client.post(
            "/api/reviews/",
            {
                "booking_ref": "CN-SPAM-1",
                "caregiver_id": self.cg_profile.pk,
                "rating": 1,
                "headline": "Spam",
                "comment": "best best good best service fast book now best great super best",
            },
            format="json",
            **parent_hdr,
        )
        self.assertEqual(spam.status_code, 201)
        self.assertTrue(spam.json()["data"]["review"]["is_suspicious"])
        self.assertEqual(spam.json()["data"]["review"]["moderation_status"], "flagged")

        self.cg_profile.refresh_from_db()
        self.assertEqual(self.cg_profile.average_rating, Decimal("5.00"))
        self.assertEqual(self.cg_profile.review_count, 1)

    def test_chatbot_intent_match_and_fallback(self):
        hit = self.client.post(
            "/api/chatbot/message/",
            {"message": "How do background checks work?", "session_id": "t1"},
            format="json",
        )
        self.assertEqual(hit.status_code, 200)
        self.assertEqual(hit.json()["data"]["intent"], "verification_rules")
        self.assertGreater(hit.json()["data"]["confidence"], 0.2)

        miss = self.client.post(
            "/api/chatbot/message/",
            {"message": "What is the weather on Mars tomorrow?", "session_id": "t2"},
            format="json",
        )
        self.assertEqual(miss.status_code, 200)
        self.assertIsNone(miss.json()["data"]["intent"])
        self.assertEqual(ChatMessageLog.objects.count(), 2)

    def test_hybrid_recommendations_cold_start_and_ranking(self):
        parent_hdr = self._auth_header("parent@test.org", "parent")
        res = self.client.post(
            "/api/recommendations/match/",
            {"location": "Mumbai", "content_weight": 0.6, "collaborative_weight": 0.4, "top_k": 5},
            format="json",
            **parent_hdr,
        )
        self.assertEqual(res.status_code, 200)
        recs = res.json()["data"]["recommendations"]
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]["full_name"], "Neha Verma")
        self.assertTrue(recs[0]["cold_start_fallback"])

    def test_admin_rbac_monitoring_and_verification_audit(self):
        parent_hdr = self._auth_header("parent@test.org", "parent")
        admin_hdr = self._auth_header("admin@test.org", "admin")

        self.assertEqual(self.client.get("/api/admin-panel/dashboard/", **parent_hdr).status_code, 403)

        mon = self.client.get("/api/admin-panel/monitoring/", **admin_hdr)
        self.assertEqual(mon.status_code, 200)
        comps = mon.json()["data"]["components"]
        self.assertEqual(comps["database"], "healthy")
        self.assertEqual(comps["ai_recommendations"], "active")
        self.assertEqual(comps["ai_fake_review_nlp"], "active")
        self.assertEqual(comps["ai_chatbot_nlp"], "active")

        decision = self.client.post(
            f"/api/admin-panel/verifications/{self.pending_profile.pk}/decision/",
            {"decision": "approve_tier_3", "remarks": "All checks cleared."},
            format="json",
            **admin_hdr,
        )
        self.assertEqual(decision.status_code, 200)
        self.pending_profile.refresh_from_db()
        self.assertEqual(self.pending_profile.verification_tier, "tier_3")
        self.assertTrue(self.pending_profile.is_visible_in_search)
        self.assertEqual(VerificationAuditLog.objects.filter(caregiver=self.pending_profile).count(), 1)
