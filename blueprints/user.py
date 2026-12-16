from flask import Blueprint , render_template , request , redirect , url_for , flash
from flask_login import login_user , login_required , current_user
from passlib.hash import sha256_crypt
from extensions import db
from models.cart import Cart
from models.cart_item import CartItem
from models.product import Product
from models.user import User
from models.payment import Payment
import requests




app=Blueprint("user",__name__)

@app.route("/user/login" , methods=["GET" , "POST"])
def login():
    if request.method == "GET":
        return render_template("user/login.html")
    else:
        register = request.form.get("register" , None)
        username = request.form.get("username" , None)
        password = request.form.get("password" , None)
        phone = request.form.get("phone" , None)
        address = request.form.get("address" , None)

        if register != None:
            user = User(username=username , password=sha256_crypt.encrypt(password) , phone=phone , address=address)
            if user == None:
                flash("نام کاربري ديگري انتخاب کنيد")
                return redirect(url_for("user.login"))

            db.session.add(user)
            db.session.commit()
            login_user(user)
            
            return redirect(url_for("user.dashboard"))

        else:
            user = User.query.filter(User.username == username).first()
            if user == None:
                flash("نام کاربري يا رمز عبور اشتباه است")
                return redirect(url_for("user.login"))

            if sha256_crypt.verify(password , user.password):
                login_user(user)
                return redirect(url_for("user.dashboard"))
            else:
                flash("نام کاربري يا رمز عبور اشتباه است")
                return redirect(url_for("user.login"))

@app.route("/user/dashboard" , methods=["GET"])
@login_required
def dashboard():
    return render_template("user/dashboard.html")


@app.route("/add-to-cart" , methods=["GET"])
@login_required
def add_to_cart():
    id = request.args.get("id")
    product = Product.query.filter(Product.id == id).first_or_404()
    
    cart = current_user.carts.filter(Cart.status =="pending").first()
    if cart == None:
        cart = Cart()
        current_user.carts.append(cart)
        db.session.add(cart)


    cart_item = cart.cart_items.filter(CartItem.product == product).first()

    if cart_item == None:

        item = CartItem(quantity = 1)
        item.price = product.price
        item.cart = cart
        item.product = product
        db.session.add(item)
    else:
        cart_item.quantity += 1
    
    
    db.session.commit()
    
    return redirect(url_for("user.cart"))

@app.route("/remove-from-cart" , methods=["GET"])
@login_required
def remove_from_cart():
    id = request.args.get("id")
    cart_item = CartItem.query.filter(CartItem.id == id).first_or_404()
    if cart_item.quantity > 1:
        cart_item.quantity -= 1
    else:
        db.session.delete(cart_item)
        
    db.session.commit()

    return redirect(url_for("user.cart"))


@app.route("/cart" , methods=["GET"])
@login_required
def cart():
    cart = current_user.carts.filter(Cart.status == "pending").first()
    return render_template("user/cart.html" , cart=cart)


@app.route('/payment', methods=['GET'])
@login_required
def payment():
    cart = current_user.carts.filter(Cart.status == 'pending').first()

    r = requests.post('https://sandbox.shepa.com/api/v1/token',
                      data={
                          'api': "sandbox",
                          'amount': cart.total_price(),
                          'callback': "http://127.0.0.1:2626/verify"
                      })
    token = r.json()['result']['token']
    url = r.json()['result']['url']

    pay = Payment(price=cart.total_price(), token=token)
    pay.cart = cart
    db.session.add(pay)
    db.session.commit()

    return redirect(url)


@app.route('/verify', methods=['GET'])
@login_required
def verify():
    token = request.args.get('token')
    pay = Payment.query.filter(Payment.token == token).first_or_404()
    r = requests.post('https://sandbox.shepa.com/api/v1/verify',
                      data={
                          'api': 'sandbox',
                          'amount': pay.price,
                          'token': token
                      })

    pay_status = bool(r.json()['success'])
    if pay_status:
        transaction_id = r.json()['result']['transaction_id']
        refid = r.json()['result']['refid']
        card_pan = r.json()['result']['card_pan']

        pay.card_pan = card_pan
        pay.transaction_id = transaction_id
        pay.refid = refid
        pay.status = 'success'
        pay.cart.status = 'paid'
        flash("پرداخت موفق آمیز بود")
    else:
        flash("پرداخت با خطا مواجه شد")
        pay.status = 'failed'

    db.session.commit()

    return redirect(url_for('user.dashboard'))


@app.route("/user/dashboard/order/<id>" , methods=["GET"])
@login_required
def order(id):
    cart = current_user.carts.filter(Cart.id == id).first_or_404()
    return render_template("user/order.html" , cart=cart)
