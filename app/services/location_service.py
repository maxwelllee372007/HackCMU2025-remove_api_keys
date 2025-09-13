from typing import List, Tuple
from geopy.distance import geodesic
from app.config import settings
from app.database import get_database
from app.models.user import Location
from bson import ObjectId


class LocationService:
    def __init__(self):
        self.radius_km = settings.location_radius_km
    
    async def find_nearby_users(
        self, 
        user_location: Location, 
        current_user_id: ObjectId,
        limit: int = 50
    ) -> List[dict]:
        """
        Find users within the specified radius of the given location
        
        Args:
            user_location: The location to search around
            current_user_id: ID of current user (to exclude from results)
            limit: Maximum number of users to return
        
        Returns:
            List of user documents with distance information
        """
        database = get_database()
        
        # For simplicity in this demo, we'll do a basic rectangular search
        # In production, you'd use MongoDB's geospatial queries
        
        # Calculate rough bounding box (not perfectly accurate but good for demo)
        lat_delta = self.radius_km / 111.0  # Rough conversion: 1 degree ≈ 111 km
        lon_delta = self.radius_km / (111.0 * abs(user_location.latitude))
        
        query = {
            "_id": {"$ne": current_user_id},
            "location.latitude": {
                "$gte": user_location.latitude - lat_delta,
                "$lte": user_location.latitude + lat_delta
            },
            "location.longitude": {
                "$gte": user_location.longitude - lon_delta,
                "$lte": user_location.longitude + lon_delta
            },
            "is_active": True
        }
        
        users = await database.users.find(query).limit(limit * 2).to_list(length=None)
        
        # Filter by actual distance and add distance info
        nearby_users = []
        user_coords = (user_location.latitude, user_location.longitude)
        
        for user in users:
            if user.get("location"):
                user_loc = user["location"]
                other_coords = (user_loc["latitude"], user_loc["longitude"])
                distance = geodesic(user_coords, other_coords).kilometers
                
                if distance <= self.radius_km:
                    user["distance_km"] = round(distance, 2)
                    nearby_users.append(user)
        
        # Sort by distance and limit results
        nearby_users.sort(key=lambda x: x["distance_km"])
        return nearby_users[:limit]
    
    async def find_nearby_users_for_prompt(
        self,
        user_location: Location,
        current_user_id: ObjectId,
        prompt_id: ObjectId,
        limit: int = 20
    ) -> Tuple[List[dict], bool]:
        """
        Find nearby users who have submitted videos for a specific prompt
        
        Args:
            user_location: The location to search around
            current_user_id: ID of current user
            prompt_id: ID of the prompt to check for
            limit: Maximum number of videos to return
        
        Returns:
            Tuple of (list of video documents with user info, user_has_submitted)
        """
        database = get_database()
        
        # First check if current user has submitted for this prompt
        user_video = await database.videos.find_one({
            "user_id": current_user_id,
            "prompt_id": prompt_id
        })
        user_has_submitted = user_video is not None
        
        # Find nearby users
        nearby_users = await self.find_nearby_users(user_location, current_user_id, limit * 2)
        nearby_user_ids = [ObjectId(user["_id"]) for user in nearby_users]
        
        if not nearby_user_ids:
            return [], user_has_submitted
        
        # Find videos from nearby users for this prompt
        videos_query = {
            "prompt_id": prompt_id,
            "user_id": {"$in": nearby_user_ids},
            "is_public": True
        }
        
        videos = await database.videos.find(videos_query).limit(limit).to_list(length=None)
        
        # Enrich videos with user information and distance
        user_map = {ObjectId(user["_id"]): user for user in nearby_users}
        
        enriched_videos = []
        for video in videos:
            user_info = user_map.get(video["user_id"])
            if user_info:
                video["user_name"] = user_info.get("name")
                video["user_location"] = user_info.get("location")
                video["distance_km"] = user_info.get("distance_km")
                enriched_videos.append(video)
        
        # Sort by distance
        enriched_videos.sort(key=lambda x: x.get("distance_km", float('inf')))
        
        return enriched_videos, user_has_submitted


# Global location service instance
location_service = LocationService()
