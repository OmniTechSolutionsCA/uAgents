"""Tests for uagents_core.contrib.protocols.negotiation."""

import pytest
from pydantic.v1 import ValidationError

from uagents_core.contrib.protocols.negotiation import (
    AcceptOffer,
    CounterOffer,
    DealAgreement,
    DeclineRequest,
    Offer,
    QuoteRequest,
    QuoteResponse,
    negotiation_protocol_spec,
)
from uagents_core.models import Model


class TestNegotiationProtocolSpec:
    def test_metadata(self):
        assert negotiation_protocol_spec.name == "AgentNegotiationProtocol"
        assert negotiation_protocol_spec.version == "0.1.0"

    def test_interactions(self):
        assert negotiation_protocol_spec.interactions == {
            QuoteRequest: {QuoteResponse, DeclineRequest},
            QuoteResponse: {Offer, DeclineRequest},
            Offer: {CounterOffer, AcceptOffer, DeclineRequest},
            CounterOffer: {Offer, AcceptOffer, DeclineRequest},
            AcceptOffer: {DealAgreement},
            DealAgreement: set(),
            DeclineRequest: set(),
        }

    def test_roles(self):
        assert negotiation_protocol_spec.roles == {
            "seller": {
                QuoteRequest,
                Offer,
                AcceptOffer,
                DealAgreement,
                DeclineRequest,
            },
            "buyer": {
                QuoteResponse,
                CounterOffer,
                AcceptOffer,
                DealAgreement,
                DeclineRequest,
            },
        }

    def test_manifest_contains_all_models(self):
        manifest = negotiation_protocol_spec.manifest()
        assert manifest["metadata"]["name"] == "AgentNegotiationProtocol"
        assert manifest["metadata"]["version"] == "0.1.0"
        assert manifest["metadata"]["digest"].startswith("proto:")
        assert len(manifest["models"]) == 7
        assert len(manifest["interactions"]) == 7

    def test_manifest_role_filters_interactions(self):
        buyer_manifest = negotiation_protocol_spec.manifest(role="buyer")
        seller_manifest = negotiation_protocol_spec.manifest(role="seller")

        buyer_requests = {entry["request"] for entry in buyer_manifest["interactions"]}
        seller_requests = {
            entry["request"] for entry in seller_manifest["interactions"]
        }

        assert buyer_requests == {
            Model.build_schema_digest(model)
            for model in (
                QuoteResponse,
                CounterOffer,
                AcceptOffer,
                DealAgreement,
                DeclineRequest,
            )
        }
        assert seller_requests == {
            Model.build_schema_digest(model)
            for model in (
                QuoteRequest,
                Offer,
                AcceptOffer,
                DealAgreement,
                DeclineRequest,
            )
        }

    def test_digest_is_stable(self):
        assert (
            negotiation_protocol_spec.digest
            == "proto:ef2c97b2d52e5358d0de0d5787da3f413927a0c999d5ff8cd0c83005f9ff2544"
        )


class TestNegotiationModels:
    def test_quote_round_trip(self):
        request = QuoteRequest(
            request_id="req-1",
            service="risk-review",
            details="BTC perp review",
            expires_at=1_800_000_000,
        )
        parsed = QuoteRequest.parse_raw(request.json())
        assert parsed == request
        assert parsed.currency == "credits"

        response = QuoteResponse(
            request_id="req-1",
            quote_id="quote-1",
            seller="agent1qseller",
            service="risk-review",
            price=15,
            expires_at=1_800_000_000,
        )
        assert QuoteResponse.parse_raw(response.json()) == response

    def test_offer_round_trip(self):
        offer = Offer(
            negotiation_id="neg-1",
            service="risk-review",
            price=8,
            expires_at=1_800_000_000,
        )
        assert Offer.parse_raw(offer.json()) == offer

        counter = CounterOffer(
            negotiation_id="neg-1",
            price=12,
            expires_at=1_800_000_000,
        )
        assert CounterOffer.parse_raw(counter.json()) == counter

    def test_accept_and_decline_round_trip(self):
        accept = AcceptOffer(negotiation_id="neg-1", price=12)
        assert AcceptOffer.parse_raw(accept.json()) == accept

        decline = DeclineRequest(reference_id="neg-1", reason="over budget")
        assert DeclineRequest.parse_raw(decline.json()) == decline

    def test_deal_agreement_round_trip(self):
        agreement = DealAgreement(
            agreement_id="agreement-1",
            negotiation_id="neg-1",
            buyer="agent1qbuyer",
            seller="agent1qseller",
            service="risk-review",
            price=12,
            accepted_at=1_799_999_000,
            expires_at=1_800_000_000,
            metadata={"receipt_id": "deal-1"},
        )
        assert DealAgreement.parse_raw(agreement.json()) == agreement
        assert agreement.metadata == {"receipt_id": "deal-1"}

    def test_models_are_uagents_models(self):
        for model in (
            QuoteRequest,
            QuoteResponse,
            Offer,
            CounterOffer,
            AcceptOffer,
            DeclineRequest,
            DealAgreement,
        ):
            assert issubclass(model, Model)
            assert Model.build_schema_digest(model).startswith("model:")

    def test_missing_required_field_raises(self):
        with pytest.raises(ValidationError):
            QuoteRequest(request_id="req-1", service="risk-review")
