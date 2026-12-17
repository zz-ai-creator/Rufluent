#[path = "../host/avatar.rs"]
mod avatar;
fn main() {
    for line in std::io::stdin().lines() {
        let line = line.unwrap();
        let mut fields = line.split('\t');
        let name = fields.next().unwrap();
        let size = fields.next().unwrap().parse().unwrap();
        let rtl = fields.next().unwrap() == "true";
        println!(
            "{}\t{}",
            avatar::initials(name, size, rtl),
            avatar::colorful(name)
        );
    }
}
