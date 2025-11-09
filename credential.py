"""
Credential Management System
Handles credential issuance, verification, and storage
"""

import hashlib
import json
import time
from typing import Dict, Any, List, Optional
from blockchainn import Transaction


class CredentialManager:
    """Manages academic credentials - issuance, verification, and storage"""
    
    def __init__(self, blockchain, identity_manager):
        self.blockchain = blockchain
        self.identity_manager = identity_manager
        self.credentials: Dict[str, Dict[str, Any]] = {}
    
    def generate_credential_id(self) -> str:
        """Generate a unique credential ID"""
        random_data = str(time.time()) + str(hash(time.time()))
        cred_hash = hashlib.sha256(random_data.encode()).hexdigest()[:16]
        return f"cred:{cred_hash}"
    
    def issue_credential(self, issuer_did: str, recipient_did: str, 
                        credential_type: str, credential_data: Dict[str, Any]) -> Dict[str, Any]:
        """Issue a new credential"""
        # Verify issuer exists and is a university
        issuer = self.identity_manager.get_identity(issuer_did)
        if not issuer:
            raise ValueError("Issuer identity not found")
        if issuer['role'] != 'university':
            raise ValueError("Only universities can issue credentials")
        
        # Verify recipient exists
        recipient = self.identity_manager.get_identity(recipient_did)
        if not recipient:
            raise ValueError("Recipient identity not found")
        
        # Create credential
        credential_id = self.generate_credential_id()
        timestamp = time.time()
        
        credential_content = {
            'id': credential_id,
            'issuer_did': issuer_did,
            'recipient_did': recipient_did,
            'type': credential_type,
            'data': credential_data,
            'issued_at': timestamp
        }
        
        # Hash credential for blockchain storage
        credential_hash = self.identity_manager.hash_credential(credential_content)
        
        # Sign credential with issuer's private key
        signature = self.identity_manager.sign_data(credential_content, issuer['private_key'])
        
        # Create complete credential
        credential = {
            'id': credential_id,
            'issuer_did': issuer_did,
            'recipient_did': recipient_did,
            'type': credential_type,
            'data': credential_data,
            'issued_at': timestamp,
            'hash': credential_hash,
            'signature': signature
        }
        
        # Store credential
        self.credentials[credential_id] = credential
        
        # Create blockchain transaction for credential issuance
        transaction = Transaction(
            transaction_type='credential_issuance',
            data={
                'credential_id': credential_id,
                'issuer_did': issuer_did,
                'recipient_did': recipient_did,
                'credential_hash': credential_hash,
                'timestamp': timestamp
            },
            timestamp=timestamp
        )
        self.blockchain.add_transaction(transaction)
        
        return credential
    
    def verify_credential(self, credential_id: str, verifier_did: Optional[str] = None) -> Dict[str, Any]:
        """Verify a credential's authenticity"""
        # Get credential
        credential = self.credentials.get(credential_id)
        if not credential:
            return {
                'verified': False,
                'error': 'Credential not found'
            }
        
        # Get issuer identity
        issuer = self.identity_manager.get_identity(credential['issuer_did'])
        if not issuer:
            return {
                'verified': False,
                'error': 'Issuer identity not found'
            }
        
        # Verify signature
        credential_content = {
            'id': credential['id'],
            'issuer_did': credential['issuer_did'],
            'recipient_did': credential['recipient_did'],
            'type': credential['type'],
            'data': credential['data'],
            'issued_at': credential['issued_at']
        }
        
        is_signature_valid = self.identity_manager.verify_signature(
            credential_content, 
            credential['signature'], 
            issuer['public_key']
        )
        
        if not is_signature_valid:
            return {
                'verified': False,
                'error': 'Signature verification failed'
            }
        
        # Verify hash integrity
        computed_hash = self.identity_manager.hash_credential(credential_content)
        if computed_hash != credential['hash']:
            return {
                'verified': False,
                'error': 'Credential hash mismatch'
            }
        
        # Verify blockchain record
        transaction_found = False
        for block in self.blockchain.chain:
            for tx in block.transactions:
                if (tx.transaction_type == 'credential_issuance' and 
                    tx.data.get('credential_id') == credential_id):
                    transaction_found = True
                    break
            if transaction_found:
                break
        
        if not transaction_found:
            return {
                'verified': False,
                'error': 'Credential not found on blockchain'
            }
        
        # Record verification on blockchain
        timestamp = time.time()
        transaction = Transaction(
            transaction_type='credential_verification',
            data={
                'credential_id': credential_id,
                'verifier_did': verifier_did,
                'timestamp': timestamp,
                'result': 'verified'
            },
            timestamp=timestamp
        )
        self.blockchain.add_transaction(transaction)
        
        return {
            'verified': True,
            'credential': credential,
            'verification_details': {
                'signature_valid': True,
                'hash_integrity': True,
                'on_blockchain': True,
                'verified_at': timestamp,
                'verifier_did': verifier_did
            }
        }
    
    def get_credentials_by_recipient(self, recipient_did: str) -> List[Dict[str, Any]]:
        """Get all credentials issued to a recipient"""
        recipient = self.identity_manager.get_identity(recipient_did)
        if not recipient:
            return []
        
        credentials = []
        for credential in self.credentials.values():
            if credential['recipient_did'] == recipient_did:
                # Don't expose signature in list views
                cred_copy = credential.copy()
                cred_copy.pop('signature', None)
                credentials.append(cred_copy)
        
        return credentials
    
    def get_credentials_by_issuer(self, issuer_did: str) -> List[Dict[str, Any]]:
        """Get all credentials issued by an issuer"""
        issuer = self.identity_manager.get_identity(issuer_did)
        if not issuer:
            return []
        
        credentials = []
        for credential in self.credentials.values():
            if credential['issuer_did'] == issuer_did:
                # Don't expose signature in list views
                cred_copy = credential.copy()
                cred_copy.pop('signature', None)
                credentials.append(cred_copy)
        
        return credentials