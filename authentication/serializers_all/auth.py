from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework import serializers
from authentication.models import *
from django.contrib.auth.models import Group

# Custom token serializer that adds additional user information to the token payload
class MyTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['username'] = user.username
        token['email'] = user.email
        token['user_groups'] = [group.name for group in user.groups.all()]
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        user = self.user
        data['username'] = user.username
        data['email'] = user.email
        data['user_group'] = user.groups.all().first().name if user.groups.exists() else None
        data['token'] = str(data['access'])
        data.pop('access')
        return data

# Serializer for user model with write-only password field
class UserSerializer(serializers.ModelSerializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)
    email = serializers.EmailField(required=False)
    
    class Meta:
        model = CustomUser
        fields = ('username', 'password', 'email')

    def validate_username(self, value):
        # Only validate if this is a new user (instance is None)
        if not self.instance and CustomUser.objects.filter(username=value).exists():
            raise serializers.ValidationError('Username already exists')
        return value

    def validate_email(self, value):
        # Only validate if this is a new user or email is being changed
        if value:
            existing_user = CustomUser.objects.filter(email=value)
            if self.instance:
                existing_user = existing_user.exclude(id=self.instance.id)
            if existing_user.exists():
                raise serializers.ValidationError('Email already exists')
        return value

# Serializer for client model with nested user serializer
class ClientSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    
    class Meta:
        model = Client
        fields = ('uuid', 'user', 'address', 'phone_number','id')

    def create(self, validated_data):
        user_data = validated_data.pop('user')
        user = CustomUser.objects.create_user(**user_data)
        group = Group.objects.get_or_create(name='client')[0]
        user.groups.add(group)
        validated_data['user'] = user
        return Client.objects.create(**validated_data)

# Serializer for stuff model with nested user serializer
class StuffSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    
    class Meta:
        model = Stuff
        fields = ('uuid', 'user', 'phone_number', 'address')

    def create(self, validated_data):
        user_data = validated_data.pop('user')
        user = CustomUser.objects.create_user(**user_data)
        group = Group.objects.get_or_create(name='staff')[0]
        user.groups.add(group)
        validated_data['user'] = user
        return Stuff.objects.create(**validated_data)
    
