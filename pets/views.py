from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .forms import PetForm
from .models import Pet
from users.models import Client
from django.contrib import messages
from django.http import JsonResponse
from django.template.loader import render_to_string
from django.http import HttpResponse
from django.utils.safestring import mark_safe


# ============================
# PET LIST (My Pets)
# ============================
@login_required
def pet_list(request):
    client = getattr(request.user, "client", None)

    if client:
        pets = Pet.objects.filter(owner=client).order_by('-created_at')
    else:
        pets = Pet.objects.none()

    return render(request, 'pets/pet_list.html', {'pets': pets})


# ============================
# ADD PET (Modal, AJAX)
# ============================
@login_required
def add_pet(request):
    client = Client.objects.get(user=request.user)

    if request.method == "POST":
        form = PetForm(request.POST, request.FILES)
        if form.is_valid():
            pet = form.save(commit=False)
            pet.owner = client
            pet.save()
            messages.success(request, "Pet added successfully.")
            return redirect("pets:pet_list")
    else:
        form = PetForm()

    return render(request, "pets/add_pet.html", {"form": form})



# ============================
# EDIT PET (Modal or normal)
# ============================
@login_required
def edit_pet(request, pk):
    pet = get_object_or_404(Pet, pk=pk)

    if pet.owner.user != request.user and not request.user.is_staff:
        messages.error(request, "You do not have permission to edit this pet.")
        return redirect('pets:pet_list')

    if request.method == 'POST':
        form = PetForm(request.POST, request.FILES, instance=pet)
        if form.is_valid():
            pet = form.save(commit=False)
            pet.owner = pet.owner
            pet.save()
            messages.success(request, "Pet updated successfully.")
            return redirect('pets:pet_list')
    else:
        form = PetForm(instance=pet)

    return render(request, 'pets/edit_pet.html', {'form': form, 'pet': pet})


# ============================
# PET DETAILS
# ============================
@login_required
def pet_detail(request, pk):
    pet = get_object_or_404(Pet, pk=pk)

    if pet.owner.user != request.user and not request.user.is_staff:
        messages.error(request, "You do not have permission to view this pet.")
        return redirect('pets:pet_list')

    return render(request, 'pets/pet_detail.html', {'pet': pet})


# ============================
# DELETE PET
# ============================
@login_required
def delete_pet(request, pk):
    pet = get_object_or_404(Pet, pk=pk)

    if pet.owner.user != request.user and not request.user.is_staff:
        messages.error(request, "You do not have permission to delete this pet.")
        return redirect('pets:pet_list')

    if request.method == 'POST':
        pet.delete()
        messages.success(request, "Pet deleted successfully.")
        return redirect('pets:pet_list')

    return render(request, 'pets/confirm_delete.html', {'pet': pet})

