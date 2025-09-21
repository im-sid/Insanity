"""
User Session Management
Handles user profiles, sessions, and data associations
"""

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Dict, Any, List, Optional
import json

@dataclass
class User:
    """User profile data model"""
    uid: str
    email: str
    display_name: Optional[str] = None
    photo_url: Optional[str] = None
    created_at: str = None
    last_login: str = None
    preferences: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow().isoformat() + "Z"
        if self.last_login is None:
            self.last_login = datetime.utcnow().isoformat() + "Z"
        if self.preferences is None:
            self.preferences = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert user to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'User':
        """Create user from dictionary"""
        return cls(**data)
    
    @classmethod
    def from_firebase_user(cls, firebase_user_info: Dict[str, Any]) -> 'User':
        """Create user from Firebase user info"""
        return cls(
            uid=firebase_user_info['uid'],
            email=firebase_user_info.get('email', ''),
            display_name=firebase_user_info.get('name') or firebase_user_info.get('displayName'),
            photo_url=firebase_user_info.get('picture') or firebase_user_info.get('photoURL')
        )
    
    def update_last_login(self):
        """Update last login timestamp"""
        self.last_login = datetime.utcnow().isoformat() + "Z"

class UserSessionManager:
    """Manages user sessions and data associations"""
    
    def __init__(self, db: Dict[str, Any]):
        """Initialize with database reference"""
        self.db = db
        
        # Initialize users collection if not exists
        if 'users' not in self.db:
            self.db['users'] = {}
    
    def create_or_update_user(self, firebase_user_info: Dict[str, Any]) -> User:
        """Create new user or update existing user profile"""
        uid = firebase_user_info['uid']
        
        if uid in self.db['users']:
            # Update existing user
            user_data = self.db['users'][uid]
            user = User.from_dict(user_data)
            
            # Update fields that might have changed
            user.email = firebase_user_info.get('email', user.email)
            user.display_name = firebase_user_info.get('name') or firebase_user_info.get('displayName') or user.display_name
            user.photo_url = firebase_user_info.get('picture') or firebase_user_info.get('photoURL') or user.photo_url
            user.update_last_login()
            
            # Save updated user
            self.db['users'][uid] = user.to_dict()
            
            print(f"✅ Updated existing user: {user.email}")
            return user
        else:
            # Create new user
            user = User.from_firebase_user(firebase_user_info)
            self.db['users'][uid] = user.to_dict()
            
            print(f"✅ Created new user: {user.email}")
            return user
    
    def get_user(self, uid: str) -> Optional[User]:
        """Get user by UID"""
        if uid in self.db['users']:
            return User.from_dict(self.db['users'][uid])
        return None
    
    def update_user_preferences(self, uid: str, preferences: Dict[str, Any]) -> bool:
        """Update user preferences"""
        if uid in self.db['users']:
            self.db['users'][uid]['preferences'].update(preferences)
            return True
        return False
    
    def associate_run_with_user(self, run_id: str, user_id: str) -> bool:
        """Associate a processing run with a user"""
        if run_id in self.db:
            self.db[run_id]['user_id'] = user_id
            print(f"✅ Associated run {run_id} with user {user_id}")
            return True
        return False
    
    def get_user_runs(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all processing runs for a specific user"""
        user_runs = []
        
        for run_id, run_data in self.db.items():
            # Skip non-run entries (like 'users')
            if run_id == 'users' or not isinstance(run_data, dict):
                continue
            
            # Check if run belongs to user
            if run_data.get('user_id') == user_id:
                user_runs.append({
                    "id": run_id,
                    "created_at": run_data.get("created_at"),
                    "status": run_data.get("status", "unknown"),
                    "input_preview": (run_data.get("input", "")[:100] + "...") if len(run_data.get("input", "")) > 100 else run_data.get("input", ""),
                    "has_business_objectives": bool(run_data.get("business_objectives", "").strip()),
                    "workflow_version": run_data.get("final", {}).get("workflow_version", "unknown") if run_data.get("final") else "unknown",
                    "is_extension": run_data.get("is_extension", False),
                    "base_run_id": run_data.get("base_run_id")
                })
        
        # Sort by creation date (newest first)
        user_runs.sort(key=lambda x: x["created_at"] or "", reverse=True)
        return user_runs
    
    def user_owns_run(self, user_id: str, run_id: str) -> bool:
        """Check if a user owns a specific run"""
        if run_id in self.db:
            return self.db[run_id].get('user_id') == user_id
        return False
    
    def get_user_run(self, user_id: str, run_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific run if user owns it"""
        if self.user_owns_run(user_id, run_id):
            return self.db[run_id]
        return None
    
    def delete_user_run(self, user_id: str, run_id: str) -> bool:
        """Delete a run if user owns it"""
        if self.user_owns_run(user_id, run_id):
            del self.db[run_id]
            print(f"✅ Deleted run {run_id} for user {user_id}")
            return True
        return False
    
    def get_user_stats(self, user_id: str) -> Dict[str, Any]:
        """Get user statistics"""
        user_runs = self.get_user_runs(user_id)
        
        completed_runs = [run for run in user_runs if run['status'] == 'completed']
        processing_runs = [run for run in user_runs if run['status'] == 'processing']
        error_runs = [run for run in user_runs if run['status'] == 'error']
        
        return {
            'total_runs': len(user_runs),
            'completed_runs': len(completed_runs),
            'processing_runs': len(processing_runs),
            'error_runs': len(error_runs),
            'success_rate': (len(completed_runs) / len(user_runs) * 100) if user_runs else 0,
            'last_run_date': user_runs[0]['created_at'] if user_runs else None
        }
    
    def migrate_anonymous_runs_to_user(self, user_id: str, anonymous_run_ids: List[str] = None) -> int:
        """Migrate anonymous runs to a user account"""
        migrated_count = 0
        
        # If no specific runs provided, migrate all runs without user_id
        if anonymous_run_ids is None:
            anonymous_run_ids = []
            for run_id, run_data in self.db.items():
                if run_id != 'users' and isinstance(run_data, dict) and not run_data.get('user_id'):
                    anonymous_run_ids.append(run_id)
        
        # Migrate specified runs
        for run_id in anonymous_run_ids:
            if self.associate_run_with_user(run_id, user_id):
                migrated_count += 1
        
        print(f"✅ Migrated {migrated_count} anonymous runs to user {user_id}")
        return migrated_count
    
    def cleanup_user_data(self, user_id: str) -> Dict[str, int]:
        """Clean up all user data (for account deletion)"""
        cleanup_stats = {
            'runs_deleted': 0,
            'user_profile_deleted': 0
        }
        
        # Delete all user runs
        run_ids_to_delete = []
        for run_id, run_data in self.db.items():
            if run_id != 'users' and isinstance(run_data, dict) and run_data.get('user_id') == user_id:
                run_ids_to_delete.append(run_id)
        
        for run_id in run_ids_to_delete:
            del self.db[run_id]
            cleanup_stats['runs_deleted'] += 1
        
        # Delete user profile
        if user_id in self.db['users']:
            del self.db['users'][user_id]
            cleanup_stats['user_profile_deleted'] = 1
        
        print(f"✅ Cleaned up user data for {user_id}: {cleanup_stats}")
        return cleanup_stats