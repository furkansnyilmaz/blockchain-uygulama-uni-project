import hashlib
import time
from fastapi import FastAPI, HTTPException
from mangum import Mangum
from web3 import Web3
import boto3
import uuid
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(root_path="/default")

handler = Mangum(app)

ALCHEMY_URL = os.getenv("ALCHEMY_URL")
CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS")
PRIVATE_KEY = os.getenv("PRIVATE_KEY")

CONTRACT_ABI = [
	{
		"inputs": [
			{
				"internalType": "string",
				"name": "hashKodu",
				"type": "string"
			}
		],
		"name": "belgeEkle",
		"outputs": [],
		"stateMutability": "nonpayable",
		"type": "function"
	},
	{
		"inputs": [
			{
				"internalType": "string",
				"name": "",
				"type": "string"
			}
		],
		"name": "belgeler",
		"outputs": [
			{
				"internalType": "uint256",
				"name": "",
				"type": "uint256"
			}
		],
		"stateMutability": "view",
		"type": "function"
	}
]

w3 = Web3(Web3.HTTPProvider(ALCHEMY_URL))

account = w3.eth.account.from_key(PRIVATE_KEY)
MY_ADDRESS = account.address

contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=CONTRACT_ABI)

@app.post("/belge-kaydet")
def register_document(document_text: str):
    try:
        doc_hash = hashlib.sha256(document_text.encode()).hexdigest()
        
        nonce = w3.eth.get_transaction_count(MY_ADDRESS)
        gas_price = w3.eth.gas_price
        
        tx = contract.functions.belgeEkle(doc_hash).build_transaction({
            'chainId': 11155111,
            'gas': 100000,
            'gasPrice': gas_price,
            'nonce': nonce,
        })
        
        signed_tx = w3.eth.account.sign_transaction(tx, private_key=PRIVATE_KEY)
        
        tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
        tx_hash_str = w3.to_hex(tx_hash)
        
        return {
            "mesaj": "Belge başarıyla blockchain ve veritabanına kaydedildi!",
            "belge_hash_kodu": doc_hash,
            "blockchain_islem_kodu_tx": tx_hash_str
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/belge-sorgula")
def verify_document(hash_kodu: str):
    timestamp = contract.functions.belgeler(hash_kodu).call()
    
    if timestamp == 0:
        return {"durum": "Geçersiz", "mesaj": "Bu hash koduna ait bir belge blockchain ağında bulunamadı."}
    
    return {
        "durum": "Geçerli / Özgün",
        "blockchain_kayit_zamani": time.ctime(timestamp)
    }