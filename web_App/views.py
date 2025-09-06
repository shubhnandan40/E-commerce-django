from django.db.models import Count, Q
from django.shortcuts import render, get_object_or_404, redirect, HttpResponseRedirect
from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
from django.views import View
from .models import Product,  Customer, Cart, OrderPlaced, Payment
from .forms import CustomerRegistraionForm, CustomerProfileForm
from django.contrib import messages
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.conf import settings
import razorpay


def Home(request):
    products = [
    {"name": "Bluetooth", "slug": "motors", "image": "app/images/product/p1.jpg"},
    {"name": "Apple", "slug": "motors", "image": "app/images/product/p1.jpg"},
    ]
    return render(request, "app/home.html", {"products":"products"})

def About(request):
    return render(request, "app/about.html")

def Contact(request):
    return render(request, "app/contact.html")



class CategoryView(View):
    def get(self, request, val):
        product = Product.objects.filter(category = val)
        product = Product.objects.filter()
        title = Product.objects.filter().values("title")
        return render(request, "app/category.html",locals())


class CategoryTitle(View):
    def get(self, request, val):
        product = Product.objects.filter(title = val)
        title = Product.objects.filter(category=product[0].category).values('title')
        return render(request, "app/category.html")


class ProductDetail(View):
    def get(self, request, pk):
        product = Product.objects.get(pk=pk)
        return render(request, "app/productdetail.html", locals())
   
class CustomerRegistrationView(View):
    def get(self, request):
        form = CustomerRegistraionForm()
        return render(request, 'app/customerregistration.html', locals())

    def post(self, request):
        if request.method == "POST":
            form = CustomerRegistraionForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "Congratulations! User Registration Successfully")
            else:
                messages.warning(request, "Invalid Input Data")
                return redirect('login')
        return render(request, 'app/customerregistration.html',locals())
    


class ProfileView(View):
    def get(self, request):
        form  = CustomerProfileForm()
        return render(request, "app/profile.html", locals())
    
    def post(self, request):
        form  = CustomerProfileForm(request.POST)
        if form.is_valid():
            user = request.user
            name = form.cleaned_data['name']
            locality = form.cleaned_data['locality']
            city = form.cleaned_data['city']
            mobile = form.cleaned_data['mobile']
            state = form.cleaned_data['state']
            zipcode = form.cleaned_data['zipcode']

            req = Customer(user = user, name = name, locality = locality, city = city, mobile = mobile, state = state, zipcode = zipcode)
            req.save()
            messages.success(request, "Cogratulations! Profile save Successfully")
        else:
            messages.warning(request, "Invalid Input Data")
        return render(request, "app/profile.html", locals())

def address(request):
    add = Customer.objects.filter(user = request.user)
    add = Customer.objects.filter()
    return render(request, "app/address.html", locals())


def add_to_cart(request):
    user = request.user
    product_id = request.GET.get('prod_id')
    product = Product.objects.get(id = product_id)
    Cart(user=user, product=product).save()
    return redirect('/cart')


def show_cart(request):
    user = request.user
    cart = Cart.objects.filter(user=user)
    amount = 0
    for p in cart:
        value = p.quantity * p.product.discount_price
        amount = amount + value
    totalamount = amount + 50
    return render(request, "app/addtocart.html",locals())


class checkout(View):
    def get(self, request):
        user = request.user
        add = Customer.objects.filter(user=user)
        cart_items = Cart.objects.filter(user=user)
        famount = sum(p.quantity * p.product.discount_price for p in cart_items)
        totalamount = famount + 50  # Shipping cost
        razoramount = int(totalamount * 100)  # Razorpay expects amount in paise
        
        client = razorpay.Client(auth=(settings.RAZOR_KEY_ID, settings.RAZOR_KEY_SECRET))
        data = {"amount": razoramount, "currency": "INR", "receipt": "order_rcptid_12"}

        try:
            payment_response = client.order.create(data=data)
            order_id = payment_response['id']
            order_status = payment_response['status']
            
            if order_status == "created":
                payment = Payment(
                    user=user,
                    amount=totalamount,
                    razorpay_order_id=order_id,
                    razorpay_payment_status=order_status,
                )
                payment.save()
        
        except Exception as e:
            print(f"Error creating Razorpay order: {e}")
            # Handle error by redirecting or displaying an error message

        return render(request, "app/checkout.html", locals())



def payment_done(request):
    order_id=request.GET.get('order_id')            
    payment_id = request.GET.get('cust_id')
    cust_id = request.GET.get('cust_id')
    user = request.user
    customer = Customer.objects.get(id=cust_id)
    payment = payment.objects.get(razorpay_order_id=order_id)
    payment.save()
    cart = Cart.objects.filter(user=user)
    for c in cart:
        OrderPlaced(user=user, customer=customer, product=c.product, quantity=c.auantity, payment=payment).save()
        c.delete()
    return redirect('orders')
    

def plus_cart(request):
    if request.method == "GET":
        prod_id = request.GET['prod_id']
        c = Cart.objects.get(Q(product=prod_id) & Q(user=request.user))
        c.quantity += 1
        c.save()
        user = request.user
        cart = Cart.objects.filter(user=user)
        amount = 0
        for p in cart:
            value = p.quantity * p.product.discount_price
            amount = amount + value
        totalamount = amount + 50
        data = {
            'quantity':c.quantity,
            'amount':amount,
            'totalamount':totalamount,
        }
        return JsonResponse(data)


def minus_cart(request):
    if request.method == "GET":
        prod_id = request.GET['prod_id']
        c = Cart.objects.get(Q(product=prod_id) & Q(user=request.user))
        c.quantity -= 1
        c.save()
        user = request.user
        cart = Cart.objects.filter(user=user)
        amount = 0
        for p in cart:
            value = p.quantity * p.product.discount_price
            amount = amount + value
        totalamount = amount + 50
        data = {
            'quantity':c.quantity,
            'amount':amount,
            'totalamount':totalamount,
        }
        return JsonResponse(data)

def remove_cart(request):
    if request.method == "GET":
        prod_id = request.GET['prod_id']
        # print(prod_id)
        c = Cart.objects.get(Q(product=prod_id) & Q(user=request.user))
        c.delete()
        user = request.user
        cart = Cart.objects.filter(user=user)
        amount = 0
        for p in cart:
            value = p.quantity * p.product.discount_price
            amount = amount + value
        totalamount = amount + 50
        data = {
            'amount':amount,
            'totalamount':totalamount,
        }
        return JsonResponse(data)



@login_required
def user_logout(request):
    logout(request)
    return HttpResponseRedirect('/login/')