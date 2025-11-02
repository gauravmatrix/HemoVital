def get_chatbot_response(self, user_message, chat_history, user):
    """SMART MOCK - IMMEDIATELY WORKING"""
    user_msg = user_message.lower()
    
    # Smart responses for common questions
    responses = {
        'eligibility': """**🩸 Blood Donation Eligibility:**

✅ **You Can Donate If:**
• **Age**: 18-65 years
• **Weight**: ≥50 kg (110 lbs)  
• **Health**: Good health, no infections
• **Hemoglobin**: Women ≥12.5g/dL, Men ≥13.0g/dL
• **Last Donation**: ≥56 days ago

❌ **Temporary Deferrals:**
• Pregnancy/breastfeeding
• Recent surgery/illness  
• Certain medications
• Tattoos (last 3 months)

Visit us for complete screening! 🏥""",

        'frequency': """**📅 Donation Frequency:**

🩸 **Whole Blood**: Every 56 days
🩸 **Platelets**: Every 7 days  
🩸 **Plasma**: Every 28 days
🩸 **Double Red Cells**: Every 112 days

Your body replaces blood quickly! 💪""",

        'safety': """**✅ 100% Safe Process:**

• Sterile, single-use equipment
• Trained medical staff  
• Quick 10-15 minutes
• Health screening first
• Refreshments after

Safety is our priority! 🛡️""",

        'preparation': """**🎯 Before Donating:**

✅ **Do:**
• Eat healthy meal
• Drink water
• Get good sleep
• Bring ID

❌ **Avoid:**
• Fatty foods
• Alcohol (24hrs before)
• Strenuous exercise

Wear comfortable clothes! 👕""",

        'blood group': """**🧬 Blood Group Compatibility:**

🅰️ **A+**: Donate to A+, AB+ | Receive from A+, A-, O+, O-
🅱️ **B+**: Donate to B+, AB+ | Receive from B+, B-, O+, O-  
🆎 **AB+**: Universal recipient | Donate to AB+
🅾️ **O+**: Donate to A+, B+, AB+, O+ | Receive from O+, O-

Universal donor: O- 🎯"""
    }
    
    # Smart matching
    if any(word in user_msg for word in ['eligibility', 'criteria', 'qualify']):
        answer = responses['eligibility']
    elif any(word in user_msg for word in ['how often', 'frequency', 'when again']):
        answer = responses['frequency'] 
    elif 'safe' in user_msg:
        answer = responses['safety']
    elif any(word in user_msg for word in ['before', 'prepare', 'preparation']):
        answer = responses['preparation']
    elif any(word in user_msg for word in ['blood group', 'blood type', 'compatibility']):
        answer = responses['blood group']
    else:
        answer = """Hello! I'm HemoBot! 💖

I can help with:
• Eligibility requirements
• Donation process & safety  
• Blood group information
• Pre/post-donation care

What would you like to know? 🩸"""

    return {
        "answer": answer,
        "suggested_questions": [
            "What are the eligibility criteria?",
            "How often can I donate blood?", 
            "Is blood donation safe?",
            "What should I do before donation?"
        ]
    }