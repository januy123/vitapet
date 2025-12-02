from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth import authenticate, login
from .models import Client
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from pets.models import Pet
from .forms import UserProfileForm, ClientProfileForm
from appointments.models import Veterinarian


def get_user_role(user):
    """Detect user role and return role name"""
    if user.is_superuser or user.is_staff:
        return "admin"
    if hasattr(user, "veterinarian"):
        return "veterinarian"
    if hasattr(user, "staff"):
        return "staff"
    if hasattr(user, "client"):
        return "client"
    return None


def get_dashboard_url(user):
    """Get appropriate dashboard URL based on user role"""
    role = get_user_role(user)
    if role == "admin":
        return "admin_dashboard"
    elif role == "veterinarian":
        return "appointments:vet_dashboard"
    elif role == "staff":
        return "billing:staff_dashboard"
    elif role == "client":
        return "client_dashboard"
    return "home"


def register_page(request):
    if request.method == "POST":
        username = request.POST.get('username')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        contact_no = request.POST.get('contact_no')
        address = request.POST.get('address')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        # Check password match
        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return redirect('register')

        # Check if username exists
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already taken.")
            return redirect('register')

        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
        )

        # Create client profile
        Client.objects.create(
            user=user,
            contact_no=contact_no,
            address=address
        )

        messages.success(request, "Account created successfully. Please login.")
        return redirect('login')

    return render(request, 'users/register.html')


def login_page(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            # Auto-detect role and redirect to appropriate dashboard
            dashboard_url = get_dashboard_url(user)
            return redirect(dashboard_url)
        else:
            messages.error(request, "Invalid username or password.")
            return redirect('login')

    return render(request, 'users/login.html')




def logout_page(request):
    logout(request)
    return redirect('login')

@login_required
def client_dashboard(request):
    if not request.user.is_authenticated:
        return redirect('/users/login/')

    return render(request, 'clients/dashboard.html')


@login_required
def profile_view(request):
    client = getattr(request.user, "client", None)
    if client is None:
        messages.error(request, "Client profile not found for this account.")
        return redirect('client_dashboard')

    if request.method == "POST":
        user_form = UserProfileForm(request.POST, instance=request.user)
        client_form = ClientProfileForm(request.POST, request.FILES, instance=client)
        if user_form.is_valid() and client_form.is_valid():
            user_form.save()
            client_form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect('profile')
    else:
        user_form = UserProfileForm(instance=request.user)
        client_form = ClientProfileForm(instance=client)

    context = {
        "user_form": user_form,
        "client_form": client_form,
        "client": client,
    }
    return render(request, "users/profile.html", context)
