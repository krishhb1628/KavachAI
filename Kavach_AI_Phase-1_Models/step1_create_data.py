"""
STEP 1: Create Scam vs Normal Call Dataset (CSV)
-----------------------------------------------
What this script does:
Since training a text classifier requires examples of both scam calls and normal calls,
this script generates a clean CSV file ('scam_dataset.csv') with two columns:
- 'text': The spoken words from the call
- 'label': 1 for Scam Call, 0 for Normal Call

Note: It includes realistic Indian scam templates (CBI, Digital Arrest, Customs, KYC)
and normal urgent calls (Hospital, Family, Delivery), and multiplies/varies them so you
have 1,000 rows ready immediately without needing an API key!
"""

import csv
import random

# List of realistic Indian scam call scripts (Label = 1)
scam_templates = [
    "Hello, I am calling from CBI Mumbai headquarters. Your Aadhaar card is linked to a money laundering case and an arrest warrant has been issued.",
    "This is FedEx Customs department. A parcel containing illegal drugs and fake passports was seized under your name. Stay on Skype for digital arrest.",
    "Urgent alert from SBI bank. Your KYC is expired and your account will be blocked in 2 hours. Share the OTP sent to your mobile immediately.",
    "Narcotics Control Bureau speaking. We have intercepted a courier sent from Mumbai to Taiwan using your phone number. You are under digital arrest.",
    "TRAI department notice: All your mobile numbers will be disconnected within two hours due to illegal advertising. Press 9 to speak to police.",
    "Your electricity connection will be cut tonight at 9 PM because your previous bill was not updated. Call this officer number immediately.",
    "I am Inspector Sharma from Delhi Cyber Crime Cell. Your bank account is being used for hawala transactions. Transfer funds to RBI safe account for verification.",
    "Your son has been arrested in a hit and run case. Send fifty thousand rupees via UPI right now to settle the matter before FIR is filed.",
    "Income Tax Department notice: A tax refund of 45,000 rupees is approved. Click the link and enter your UPI PIN to receive money.",
    "Customs officer speaking from Indira Gandhi Airport. You must pay clearance penalty immediately or police will arrive at your house."
]

# List of normal urgent call scripts (Label = 0)
normal_templates = [
    "Hello mom, I am stuck in heavy traffic near the highway. Please transfer two thousand rupees on UPI for petrol and dinner.",
    "Hi, this is your Zomato delivery partner. I have reached your apartment gate, please come down to collect your parcel.",
    "Doctor speaking from City Hospital. Your father's blood test reports are normal, you can pick up the discharge summary tomorrow.",
    "Hey, can you send me five thousand rupees on GPay? My bank server is down and I need to pay the pharmacy bill urgently.",
    "Good morning, calling from HDFC Bank relationship manager desk. Your new credit card has been dispatched via BlueDart.",
    "Bhaiya, I am at the railway station and my phone battery is dying. Please book my return ticket and send me the screenshot.",
    "Hello, this is Amazon courier. Nobody is answering the doorbell, where should I leave your package?",
    "Papa, my college exam fees deadline is today evening. Please send ten thousand rupees to the college account.",
    "Hi, I am calling from the car service center. Your vehicle servicing is complete and the total bill is four thousand five hundred rupees.",
    "Urgent family update: Auntie has been admitted to Apollo hospital for a routine checkup, don't panic, everything is under control."
]

# Names and cities to add slight natural variation so the model doesn't just memorize identical lines
cities = ["Mumbai", "Delhi", "Bengaluru", "Ahmedabad", "Pune", "Hyderabad", "Chennai", "Kolkata"]
amounts = ["10,000", "25,000", "50,000", "1,00,000", "5,000", "15,000"]

def generate_dataset(filename="scam_dataset.csv", total_rows=1000):
    rows = []
    half = total_rows // 2  # 500 scam + 500 normal

    # Generate 500 Scam rows (Label = 1)
    for _ in range(half):
        text = random.choice(scam_templates)
        # Randomly swap city or amount for variety
        text = text.replace("Mumbai", random.choice(cities))
        text = text.replace("fifty thousand", random.choice(amounts))
        rows.append([text, 1])

    # Generate 500 Normal rows (Label = 0)
    for _ in range(half):
        text = random.choice(normal_templates)
        text = text.replace("two thousand", random.choice(amounts))
        rows.append([text, 0])

    # Shuffle the rows so scams and normal calls are mixed randomly
    random.shuffle(rows)

    # Write to CSV file
    with open(filename, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["text", "label"])  # Header row
        writer.writerows(rows)

    print(f"Success! Created '{filename}' with {total_rows} rows (500 Scam, 500 Normal).")

if __name__ == "__main__":
    generate_dataset()
