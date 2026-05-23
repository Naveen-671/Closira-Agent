from pydantic import BaseModel, Field
from typing import Literal, Optional, List

class RouterOutput(BaseModel):
    """Classification of the user's latest message to decide routing."""
    intent: Literal["faq", "qualification", "escalation", "end_conversation"] = Field(
        ..., 
        description="The primary intent of the user. 'faq' for questions, 'qualification' for providing info, 'escalation' if they want a human, 'end_conversation' if they say goodbye."
    )
    sentiment: Literal["positive", "neutral", "frustrated", "angry"] = Field(
        ..., 
        description="The emotional tone of the message."
    )
    confidence: float = Field(
        ..., 
        ge=0.0, le=1.0, 
        description="Confidence score (0.0 to 1.0) of this classification."
    )
    reasoning: str = Field(
        ..., 
        description="Brief explanation of why this intent and sentiment were chosen."
    )

class FAQResponse(BaseModel):
    """Structured response for FAQ queries based strictly on the SOP."""
    answer: str = Field(
        ..., 
        description="The exact answer to provide to the user, formulated strictly from the SOP in a polite tone."
    )
    is_in_sop: bool = Field(
        ..., 
        description="True if the question could be answered using the provided SOP, False if the information is missing from the SOP."
    )
    sop_section_used: str = Field(
        ..., 
        description="The section of the SOP that was used to formulate the answer, or empty if is_in_sop is False."
    )

class QualificationExtraction(BaseModel):
    """Extraction of lead qualification data and management of the question flow."""
    response_to_user: str = Field(
        ...,
        description="The polite message to send back to the user acknowledging their input (if any) and asking the next question."
    )
    extracted_field: Optional[str] = Field(
        None, 
        description="The name of the field (e.g., 'business_type', 'team_size') that the user just provided an answer to. Null if none."
    )
    extracted_value: Optional[str] = Field(
        None, 
        description="The extracted value for the field. Null if none."
    )
    next_question: Optional[str] = Field(
        None, 
        description="The exact text of the next question to ask from the required list. Null if all questions have been asked."
    )

class EscalationInfo(BaseModel):
    """Information generated when handing off to a human agent."""
    handoff_message: str = Field(
        ..., 
        description="The polite message explaining to the user that they are being transferred to a human agent."
    )
    reason: str = Field(
        ..., 
        description="A concise reason for the escalation (for internal logs)."
    )

class ConversationSummary(BaseModel):
    """Final summary of the conversation."""
    customer_intent: str = Field(..., description="Overall intent of the customer (e.g., 'Inquiring about prices', 'Booking appointment').")
    key_details_collected: dict = Field(..., description="Key-value pairs of the qualification details collected.")
    qualification_status: Literal["qualified", "partially_qualified", "not_qualified"] = Field(..., description="The qualification status based on collected details.")
    sop_gaps_identified: List[str] = Field(..., description="List of questions the customer asked that were not covered by the SOP.")
    escalation_occurred: bool = Field(..., description="True if the conversation was escalated to a human.")
    escalation_reason: str = Field(..., description="Reason for escalation, or empty if not escalated.")
    recommended_next_action: str = Field(..., description="What the human team should do next with this customer.")
